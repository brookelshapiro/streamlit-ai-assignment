import streamlit as st
import requests

# 1. Setup Page Title and Sidebar
st.set_page_config(page_title="AI Assistant", layout="wide")

with st.sidebar:
    st.title("🤖 Model Settings")
    # You can add model selection or parameters here later
    st.markdown("---")
    st.caption("Powered by Hugging Face")

# 2. Display the Title
st.title("AI Chat Assistant")
st.write("Welcome! Ask me anything.")

# 3. Initialize Chat History (This keeps the conversation from disappearing)
if "messages" not in st.session_state:
    st.session_state.messages = []

# 4. Display existing messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 5. User Input
if prompt := st.chat_input("What is on your mind?"):
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message
    with st.chat_message("user"):
        st.markdown(prompt)

    # Placeholder for AI Response (We'll connect the API next!)
    with st.chat_message("assistant"):
        st.write("I'm listening! (API connection coming soon...)")