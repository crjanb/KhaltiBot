document.addEventListener('DOMContentLoaded', () => {
    const chatContainer = document.getElementById('chat-container');
    const chatForm = document.getElementById('chat-form');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');

    // Create typing indicator element
    const typingIndicator = document.createElement('div');
    typingIndicator.className = 'typing-indicator';
    typingIndicator.innerHTML = '<div class="dot"></div><div class="dot"></div><div class="dot"></div>';
    chatContainer.appendChild(typingIndicator);

    function scrollToBottom() {
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    function addMessage(text, sender) {
        if (sender === 'bot') {
            const container = document.createElement('div');
            container.className = 'message-container bot-message-container';

            const avatarDiv = document.createElement('div');
            avatarDiv.className = 'message-avatar';
            avatarDiv.innerHTML = '<img src="assets/logo.png" alt="Bot">';

            const messageDiv = document.createElement('div');
            messageDiv.className = 'message bot-message';

            const contentDiv = document.createElement('div');
            contentDiv.className = 'message-content';
            contentDiv.innerHTML = text.replace(/\n/g, '<br>'); // Support line breaks

            messageDiv.appendChild(contentDiv);

            container.appendChild(avatarDiv);
            container.appendChild(messageDiv);

            chatContainer.insertBefore(container, typingIndicator);
        } else {
            // User message (no avatar)
            const messageDiv = document.createElement('div');
            messageDiv.className = 'message user-message';

            const contentDiv = document.createElement('div');
            contentDiv.className = 'message-content';
            contentDiv.textContent = text;

            messageDiv.appendChild(contentDiv);
            chatContainer.insertBefore(messageDiv, typingIndicator);
        }

        scrollToBottom();
    }

    function showTyping() {
        typingIndicator.style.display = 'flex';
        // Hide avatar for typing indicator (optional, or we could add it there too)
        scrollToBottom();
    }

    function hideTyping() {
        typingIndicator.style.display = 'none';
    }

    async function handleSubmit(e) {
        e.preventDefault();
        const message = userInput.value.trim();

        if (!message) return;

        // Disable input
        userInput.value = '';
        userInput.disabled = true;
        sendBtn.disabled = true;

        addMessage(message, 'user');
        showTyping();

        try {
            const response = await fetch('/query', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ question: message })
            });

            if (!response.ok) {
                throw new Error('Network response was not ok');
            }

            const data = await response.json();
            hideTyping();
            addMessage(data.response, 'bot');



        } catch (error) {
            console.error('Error:', error);
            hideTyping();
            addMessage("Sorry, something went wrong. Please check if the backend is running.", 'bot');
        } finally {
            userInput.disabled = false;
            sendBtn.disabled = false;
            userInput.focus();
            scrollToBottom();
        }
    }

    chatForm.addEventListener('submit', handleSubmit);

    // Expose quick reply function to global scope
    window.sendQuickReply = function (text) {
        userInput.value = text;
        // Trigger submit handler manually
        const event = new Event('submit');
        chatForm.dispatchEvent(event);

        // Hide quick replies after selection (optional, but cleaner)
        const quickReplies = document.querySelector('.quick-replies');
        if (quickReplies) {
            quickReplies.style.display = 'none';
        }
    };
});
