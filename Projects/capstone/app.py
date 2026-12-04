import streamlit as st
from pypdf import PdfReader

from placement_agent import run_agent

st.set_page_config(
    page_title="AI Placement Copilot",
    page_icon="🎯"
)

st.title("AI Placement Copilot")

st.write(
    "Your AI-powered career preparation assistant."
)

if "resume_text" not in st.session_state:
    st.session_state.resume_text = ""

if "messages" not in st.session_state:
    st.session_state.messages = []

uploaded_file = st.file_uploader(
    "Upload your resume",
    type=["pdf"]
)

if uploaded_file:
    reader = PdfReader(uploaded_file)

    st.session_state.resume_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )

    st.success("Resume uploaded!")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask your placement assistant")

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        if not st.session_state.resume_text:
            answer = "Please upload your resume first."
        else:
            answer = run_agent(
                prompt,
                st.session_state.resume_text
            )

        st.markdown(answer)

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer
    })