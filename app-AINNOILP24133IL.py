
import os
import uuid
import html as html_lib
import streamlit as st
from ingest import ingest_file
from chatbot import retrieve_context, ask_groq

st.set_page_config(page_title="RAG Chatbot", layout="wide")

# Initialize session state
if "conversations" not in st.session_state:
    st.session_state.conversations = {}
if "current_conv_id" not in st.session_state:
    st.session_state.current_conv_id = None
if "last_chunk_count" not in st.session_state:
    st.session_state.last_chunk_count = None  # Store last chunk count

def create_new_conversation():
    conv_id = str(uuid.uuid4())
    st.session_state.conversations[conv_id] = []
    st.session_state.current_conv_id = conv_id

def delete_conversation(conv_id):
    """Delete a conversation by ID."""
    if conv_id in st.session_state.conversations:
        del st.session_state.conversations[conv_id]
        # If we deleted the active conversation, reset selection
        if st.session_state.current_conv_id == conv_id:
            st.session_state.current_conv_id = None

def is_generic_query(query):
    generic_words = {"hi", "hello", "hey", "thanks", "thank you", "how are you"}
    return query.lower().strip() in generic_words

def answer_query(query, context_docs):
    if is_generic_query(query):
        system_prompt = "You are a friendly assistant. Respond conversationally."
        return ask_groq(system_prompt, query)
    else:
        system_prompt = (
            "You are a helpful assistant. Use the provided context and give a concise, accurate, and well-referenced answer."
        )
        context_text = "\n\n".join(
            [f"[Source: {doc.metadata.get('source', 'N/A')}] {doc.page_content}" for doc in context_docs]
        )
        full_prompt = f"Context:\n{context_text}\n\nQuestion: {query}"
        return ask_groq(system_prompt, full_prompt)

# Sidebar
with st.sidebar:
    st.title("📂 Files & Conversations")

    uploaded = st.file_uploader("Upload PDF/Text", type=["pdf", "txt"])
    if uploaded:
        save_path = os.path.join("uploads", uploaded.name)
        with open(save_path, "wb") as f:
            f.write(uploaded.getbuffer())
        if st.button("Ingest"):
            chunk_count = ingest_file(save_path)  # Get number of chunks
            st.session_state.last_chunk_count = chunk_count
            st.success(f"File ingested successfully! ✅ Chunks created: {chunk_count}")

    # Show last chunk count if available
    if st.session_state.last_chunk_count is not None:
        st.info(f"📄 Last ingestion created **{st.session_state.last_chunk_count}** chunks.")

    st.markdown("---")
    st.header("🗂 Conversations")

    if st.button("➕ New Conversation"):
        create_new_conversation()

    # Show existing conversations with delete buttons
    for conv_id, messages in list(st.session_state.conversations.items()):
        col1, col2 = st.columns([4, 1])
        with col1:
            if messages:
                first_user_msg = next(
                    (m["message"] for m in messages if m["role"] == "user"), "No user messages"
                )
                title = first_user_msg[:30] + ("..." if len(first_user_msg) > 30 else "")
            else:
                title = "Empty conversation"
            if st.button(title, key=f"select_{conv_id}"):
                st.session_state.current_conv_id = conv_id
        with col2:
            if st.button("🗑", key=f"delete_{conv_id}"):
                delete_conversation(conv_id)
                st.rerun()

# Main window
st.title("💬 Chat")

if st.session_state.current_conv_id is None:
    st.info("Please create a new conversation or select one from the sidebar.")
    st.stop()

messages = st.session_state.conversations[st.session_state.current_conv_id]

# Input form FIRST
with st.form("input_form", clear_on_submit=True):
    query = st.text_input("Ask a question")
    submitted = st.form_submit_button("Send")

    if submitted and query.strip():
        messages.append({"role": "user", "message": query})

        with st.spinner("Generating answer..."):
            results = retrieve_context(query)
            answer = answer_query(query, results)

        messages.append({"role": "bot", "message": answer})
        st.session_state.conversations[st.session_state.current_conv_id] = messages


st.markdown(
    """
    <style>
    /* ===== Theme Colors ===== */
    :root {
        --primary-color: #6366F1; /* Vibrant Indigo */
        --secondary-color: #14B8A6; /* Teal */
        --background-color: #F9FAFB; /* Ultra Light Gray */
        --secondary-bg-color: #E5E7EB; /* Soft Gray */
        --text-color: #111827; /* Near Black */
    }

    /* ===== Page Background ===== */
    body {
        background-color: var(--background-color);
        color: var(--text-color);
        font-family: 'Segoe UI', sans-serif;
    }

    /* ===== Chat Box ===== */
    .chat-box {
        height: calc(100vh - 220px);
        overflow: auto;
        padding: 18px;
        border-radius: 12px;
        background: var(--secondary-bg-color);
        border: 1px solid #d1d5db;
        box-shadow: 0px 2px 6px rgba(0,0,0,0.05);
    }

    /* ===== User Bubble ===== */
    .user-bubble {
        text-align: right;
        background: var(--primary-color);
        color: white;
        display: inline-block;
        padding: 10px 14px;
        border-radius: 14px;
        margin: 8px 0;
        max-width: 80%;
        word-wrap: break-word;
        box-shadow: 0px 2px 4px rgba(0,0,0,0.1);
    }

    /* ===== Bot Bubble ===== */
    .bot-bubble {
        text-align: left;
        background: white;
        color: var(--text-color);
        display: inline-block;
        padding: 10px 14px;
        border-radius: 14px;
        margin: 8px 0;
        max-width: 80%;
        word-wrap: break-word;
        border: 1px solid #e5e7eb;
        box-shadow: 0px 2px 4px rgba(0,0,0,0.05);
    }

    /* ===== Buttons ===== */
    .stButton>button {
        background-color: var(--primary-color);
        color: white;
        border: none;
        padding: 8px 18px;
        border-radius: 8px;
        font-weight: 500;
        transition: background-color 0.3s ease;
    }
    .stButton>button:hover {
        background-color: var(--secondary-color);
        color: white;
    }

    /* ===== Sidebar ===== */
    section[data-testid="stSidebar"] {
        background-color: var(--secondary-bg-color);
    }
    </style>
    """,
    unsafe_allow_html=True
)


html_messages = ""
for msg in messages:
    safe_text = html_lib.escape(msg["message"]).replace("\n", "<br>")
    if msg["role"] == "user":
        html_messages += f'<div style="display:flex;justify-content:flex-end;"><div class="user-bubble">{safe_text}</div></div>'
    else:
        html_messages += f'<div style="display:flex;justify-content:flex-start;"><div class="bot-bubble">{safe_text}</div></div>'

st.markdown(f'<div class="chat-box">{html_messages}</div>', unsafe_allow_html=True)
