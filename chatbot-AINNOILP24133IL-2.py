# chatbot.py
import os
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
import requests


load_dotenv()

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_db")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  

def retrieve_context(query, top_k=5):
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)
    results = db.similarity_search(query, k=top_k)
    return results

def ask_groq(system_prompt, user_prompt, model="gemma2-9b-it", max_tokens=700):
    """
    Calls the Groq API to get a response from the Gemma model.
    """
    url = "https://api.groq.com/openai/v1/chat/completions"  # Groq endpoint

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": model,  
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": max_tokens
    }

    r = requests.post(url, headers=headers, json=payload)
    r.raise_for_status()  # Raise exception for HTTP errors
    return r.json()["choices"][0]["message"]["content"]
