"""
utils/ollama.py - Ollama 本地模型客户端（qwen:7b）
"""
import httpx

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen:7b"


def chat_completion(messages: list[dict], temperature: float = 0.7, max_tokens: int = 2048) -> str:
    """
    调用 Ollama qwen:7b 模型生成回复
    Args:
        messages: [{"role": "system"/"user"/"assistant", "content": "..."}]
    Returns:
        模型生成的文本内容
    """
    with httpx.Client(timeout=180.0) as client:
        resp = client.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                },
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["message"]["content"]
