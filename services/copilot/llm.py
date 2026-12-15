"""Thin Ollama client (local, free). Swap OLLAMA_URL/model for any Ollama-compatible server."""
import os
import httpx

URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
CHAT_MODEL = os.environ.get("COPILOT_MODEL", "qwen2.5:3b")
EMBED_MODEL = os.environ.get("COPILOT_EMBED", "nomic-embed-text")


def chat(messages, tools=None, fmt=None) -> dict:
    body = {"model": CHAT_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0, "seed": 7}}
    if tools: body["tools"] = tools
    if fmt: body["format"] = fmt
    r = httpx.post(f"{URL}/api/chat", json=body, timeout=300); r.raise_for_status()
    return r.json()["message"]


def embed(texts):
    r = httpx.post(f"{URL}/api/embed", json={"model": EMBED_MODEL, "input": texts}, timeout=120); r.raise_for_status()
    return r.json()["embeddings"]
