"""
agents/utils/llm_factory.py — LLM Factory
"""

import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY   = os.getenv("GROQ_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

def build_llm(
    provider: str = "groq",
    model: str = "openai/gpt-oss-120b",
    temperature: float = 0.0,
):
    # Use the environment variable if present, overriding legacy hardcoded models
    if model in ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"]:
        model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=model,
            groq_api_key=GROQ_API_KEY,
            temperature=temperature,
        )
    elif provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model,
            google_api_key=GEMINI_API_KEY,
            temperature=temperature,
        )
    else:
        raise ValueError(
            f"Unknown provider '{provider}'. Supported: 'groq', 'gemini'."
        )
