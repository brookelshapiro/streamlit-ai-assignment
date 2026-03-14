import streamlit as st
import requests
from datetime import datetime
import os
import json
import time

# Page setup (required)
st.set_page_config(page_title="My AI Chat", layout="wide")

# Token safety check (required)
if "HF_TOKEN" not in st.secrets or not st.secrets["HF_TOKEN"]:
    st.error("Missing Hugging Face token. Add HF_TOKEN to .streamlit/secrets.toml")
    st.stop()

hf_token = st.secrets["HF_TOKEN"]

# API setup
ENDPOINT = "https://router.huggingface.co/v1/chat/completions"
MODEL = "meta-llama/Llama-3.2-1B-Instruct"
headers = {"Authorization": f"Bearer {hf_token}"}

st.title("My AI Chat")

CHATS_DIR = "chats"
if os.path.exists(CHATS_DIR) and not os.path.isdir(CHATS_DIR):
    st.error("A file named 'chats' exists, but a folder is required. Rename or delete the file and reload.")
    st.stop()
os.makedirs(CHATS_DIR, exist_ok=True)

MEMORY_FILE = "memory.json"

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
            if isinstance(data, dict):
                return data
    except (json.JSONDecodeError, OSError):
        return {}
    return {}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(memory, file, indent=2)

def merge_memory(existing, updates):
    for key, value in updates.items():
        if value is None or value == "":
            continue
        existing[key] = value
    return existing

def build_memory_prompt(memory):
    if not memory:
        return "You are a helpful assistant."
    memory_lines = []
    for key, value in memory.items():
        memory_lines.append(f"- {key}: {value}")
    memory_text = "\n".join(memory_lines)
    return (
        "You are a helpful assistant. Use the following user memory to personalize responses:\n"
        f"{memory_text}"
    )

def extract_memory_from_text(user_text):
    instruction = (
        "Given this user message, extract any personal facts or preferences as a JSON object. "
        "Use short keys like name, language, interests, communication_style, favorite_topics. "
        "If none, return {}. Only return JSON."
    )
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": instruction},
            {"role": "user", "content": user_text}
        ],
        "max_tokens": 128,
    }
    try:
        response = requests.post(ENDPOINT, headers=headers, json=payload, timeout=30)
        if response.status_code != 200:
            return {}
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1:
            return {}
        json_text = content[start:end + 1]
        data = json.loads(json_text)
        if isinstance(data, dict):
            return data
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError):
        return {}
    return {}

def format_timestamp():
    return datetime.now().strftime("%b %d, %I:%M %p")

def make_title_from_message(text):
    clean_text = text.strip()
    if not clean_text:
        return "New Chat"
    if len(clean_text) > 30:
        return clean_text[:30] + "..."
    return clean_text

def create_new_chat():
    chat_id = st.session_state.next_chat_id
    st.session_state.next_chat_id += 1
    new_chat = {
        "id": chat_id,
        "title": "New Chat",
        "created_at": format_timestamp(),
        "messages": []
    }
    st.session_state.chats.append(new_chat)
    st.session_state.active_chat_id = chat_id
    save_chat_to_file(new_chat)

def get_active_chat():
    for chat in st.session_state.chats:
        if chat["id"] == st.session_state.active_chat_id:
            return chat
    return None

def chat_file_path(chat_id):
    return os.path.join(CHATS_DIR, f"chat_{chat_id}.json")

def save_chat_to_file(chat):
    path = chat_file_path(chat["id"])
    with open(path, "w", encoding="utf-8") as file:
        json.dump(chat, file, indent=2)

def load_chats_from_files():
    chats = []
    for filename in os.listdir(CHATS_DIR):
        if filename.endswith(".json"):
            path = os.path.join(CHATS_DIR, filename)
            try:
                with open(path, "r", encoding="utf-8") as file:
                    chat = json.load(file)
                    if "id" in chat and "title" in chat and "messages" in chat:
                        chats.append(chat)
            except (json.JSONDecodeError, OSError):
                continue
    return chats

# Part C: chat management data
if "chats" not in st.session_state:
    st.session_state.chats = load_chats_from_files()
if "next_chat_id" not in st.session_state:
    if st.session_state.chats:
        max_id = max(chat["id"] for chat in st.session_state.chats)
        st.session_state.next_chat_id = max_id + 1
    else:
        st.session_state.next_chat_id = 1
if "active_chat_id" not in st.session_state:
    if st.session_state.chats:
        st.session_state.active_chat_id = st.session_state.chats[0]["id"]
    else:
        st.session_state.active_chat_id = None

if not st.session_state.chats:
    create_new_chat()

# Sidebar: chat navigation
with st.sidebar:
    st.title("Chats")
    if st.button("New Chat"):
        create_new_chat()
        st.rerun()

    chat_list = st.container(height=400)
    with chat_list:
        for chat in st.session_state.chats:
            is_active = chat["id"] == st.session_state.active_chat_id
            left_col, right_col = st.columns([0.85, 0.15])
            with left_col:
                if st.button(
                    chat["title"],
                    key=f"chat_{chat['id']}",
                    type="primary" if is_active else "secondary"
                ):
                    st.session_state.active_chat_id = chat["id"]
                    st.rerun()
                st.caption(chat["created_at"])
            with right_col:
                if st.button("✕", key=f"delete_{chat['id']}"):
                    st.session_state.chats = [
                        c for c in st.session_state.chats if c["id"] != chat["id"]
                    ]
                    try:
                        os.remove(chat_file_path(chat["id"]))
                    except OSError:
                        pass
                    if st.session_state.active_chat_id == chat["id"]:
                        if st.session_state.chats:
                            st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                        else:
                            st.session_state.active_chat_id = None
                    st.rerun()

    if "memory" not in st.session_state:
        st.session_state.memory = load_memory()

    with st.expander("User Memory"):
        st.json(st.session_state.memory)
        if st.button("Clear Memory"):
            st.session_state.memory = {}
            save_memory(st.session_state.memory)
            st.rerun()

active_chat = get_active_chat()

if active_chat is None:
    st.info("No chats yet. Click New Chat in the sidebar to start one.")
    st.stop()

# Render conversation history for the active chat
for message in active_chat["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input bar fixed at the bottom by Streamlit
user_input = st.chat_input("Type a message and press Enter")

if user_input:
    # 1. Add user message to history and show it
    active_chat["messages"].append({"role": "user", "content": user_input})
    if active_chat["title"] == "New Chat":
        active_chat["title"] = make_title_from_message(user_input)
    save_chat_to_file(active_chat)
    with st.chat_message("user"):
        st.markdown(user_input)

    # 2. Send full history to the model for context
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": build_memory_prompt(st.session_state.memory)}
        ] + active_chat["messages"],
        "max_tokens": 256,
        "stream": True,
    }

    # 3. Show assistant reply
    with st.chat_message("assistant"):
        placeholder = st.empty()
        streamed_text = ""
        with st.spinner("Thinking..."):
            try:
                response = requests.post(
                    ENDPOINT,
                    headers=headers,
                    json=payload,
                    stream=True,
                    timeout=30
                )
                if response.status_code == 200:
                    for line in response.iter_lines(decode_unicode=True):
                        if not line:
                            continue
                        if not line.startswith("data: "):
                            continue
                        data = line.replace("data: ", "", 1).strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            if "error" in chunk:
                                st.error(f"API error: {chunk['error']}")
                                break

                            choices = chunk.get("choices", [])
                            if not choices:
                                continue

                            choice = choices[0]
                            delta = ""
                            if "delta" in choice and isinstance(choice["delta"], dict):
                                delta = choice["delta"].get("content", "")
                            elif "message" in choice and isinstance(choice["message"], dict):
                                delta = choice["message"].get("content", "")

                            if delta:
                                streamed_text += delta
                                placeholder.markdown(streamed_text)
                                time.sleep(0.02)
                        except json.JSONDecodeError:
                            continue

                    active_chat["messages"].append({"role": "assistant", "content": streamed_text})
                    save_chat_to_file(active_chat)

                    memory_update = extract_memory_from_text(user_input)
                    if memory_update:
                        st.session_state.memory = merge_memory(
                            st.session_state.memory,
                            memory_update
                        )
                        save_memory(st.session_state.memory)
                else:
                    st.error(f"API error {response.status_code}: {response.text}")
            except requests.exceptions.RequestException as e:
                st.error(f"Network error: {e}")
