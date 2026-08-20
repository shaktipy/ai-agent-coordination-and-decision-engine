"""
agents/utils/llm_factory.py — LLM Factory
"""

import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

def build_llm(
    provider: str = "groq",
    model: str = "openai/gpt-oss-120b",
    temperature: float = 0.0,
):
    # Always use Groq — resolve model from env to avoid stale hardcoded names
    if model in ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]:
        model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

    from langchain_groq import ChatGroq
    return ChatGroq(
        model=model,
        groq_api_key=GROQ_API_KEY,
        temperature=temperature,
    )
