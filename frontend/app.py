import streamlit as st
import requests
from utils import format_chat_history

import os

API_URL = os.getenv("API_URL", "http://localhost:8000/query")

st.set_page_config(page_title="Khalti RAG Chatbot", page_icon="🤖")

st.title("Khalti Customer Support Bot 🤖")
st.markdown("Ask me anything about Khalti services!")

# Sidebar for actions
with st.sidebar:
    st.header("Actions")
    if st.download_button(
        label="Download Chat History",
        data=format_chat_history(st.session_state.get("messages", [])),
        file_name="chat_history.txt",
        mime="text/plain"
    ):
        st.success("Ready for download!")


# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# React to user input
if prompt := st.chat_input("How can I help you today?"):
    # Display user message in chat message container
    st.chat_message("user").markdown(prompt)
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Call backend
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = requests.post(API_URL, json={"question": prompt})
                if response.status_code == 200:
                    answer = response.json().get("response", "No response from server.")
                else:
                    answer = f"Error: {response.text}"
            except Exception as e:
                answer = f"Connection Error: {e}"
        
        st.markdown(answer)
    
    # Add assistant response to chat history
    st.session_state.messages.append({"role": "assistant", "content": answer})
