import streamlit as st

st.title("Environment Check")
st.write("If you see a dark blue background, your config.toml is working!")
st.write(f"HF Token loaded: {'Yes' if st.secrets['HF_TOKEN'] else 'No'}")