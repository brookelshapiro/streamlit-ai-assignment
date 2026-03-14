import streamlit as st
import requests

# 1. Setup Page Title
st.set_page_config(page_title="AI Assistant", layout="wide")

# 2. Token Safety Check (Required by your assignment)
if "HF_TOKEN" not in st.secrets:
    st.error("Missing Hugging Face Token! Please add it to .streamlit/secrets.toml")
    st.stop() # Stops the app from running further and crashing

hf_token = st.secrets["HF_TOKEN"]

# 3. API Setup (Exact requirements from your prompt)
ENDPOINT = "https://router.huggingface.co/v1/chat/completions"
MODEL = "meta-llama/Llama-3.2-1B-Instruct"
headers = {"Authorization": f"Bearer {hf_token}"}

# Sidebar UI
with st.sidebar:
    st.title("🤖 Model Settings")
    st.write(f"Model: {MODEL}")
    if st.button("Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# 4. Chat UI Logic
st.title("AI Chat Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask me anything..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            # Payload structure required by your assignment
            payload = {
                "model": MODEL,
                "messages": st.session_state.messages, # Sends full history
                "max_tokens": 512
            }
            
            try:
                response = requests.post(ENDPOINT, headers=headers, json=payload)
                
                if response.status_code == 200:
                    result = response.json()
                    answer = result['choices'][0]['message']['content']
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                else:
                    st.error(f"API Error {response.status_code}: {response.text}")
                    
            except Exception as e:
                st.error(f"Connection Error: {e}")