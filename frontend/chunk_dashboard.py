"""
 Retrieves most similar chunk only
"""



import streamlit as st
import requests
from utils import format_chat_history

# Changed URL to point to /retrieve
API_URL = "http://localhost:8000/retrieve"

st.set_page_config(page_title="Khalti Legacy Chatbot", page_icon="📜")

st.title("Khalti FAQ Search 📜")
st.markdown("Retrieves the most similar FAQ for your query without AI generation.")

# Sidebar for actions
with st.sidebar:
    st.header("Actions")
    if st.download_button(
        label="Download Chat History",
        data=format_chat_history(st.session_state.get("messages", [])),
        file_name="chat_history_retrieval.txt",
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
if prompt := st.chat_input("Search for an FAQ..."):
    # Display user message in chat message container
    st.chat_message("user").markdown(prompt)
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Call backend (this time calling /retrieve)
    with st.chat_message("assistant"):
        with st.spinner("Searching..."):
            try:
                response = requests.post(API_URL, json={"question": prompt})
                if response.status_code == 200:
                    answer = response.json().get("response", "No response from server.")
                else:
                    answer = f"Error: {response.text}"
            except Exception as e:
                answer = f"Connection Error: {e}"
        
        st.markdown(f"\n{answer}")
    
    # Add assistant response to chat history
    st.session_state.messages.append({"role": "assistant", "content": answer})
