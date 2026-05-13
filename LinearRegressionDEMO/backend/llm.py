"""
DeepSeek LLM 调用封装
统一入口：call_deepseek(prompt) -> dict | str
"""
import json
import os
import re
import requests

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com") + "/v1/chat/completions"
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
TEMPERATURE = 0.3


def call_deepseek(prompt: str) -> dict:
    """
    调用 DeepSeek API，返回解析后的 JSON dict。
    若 LLM 返回非 JSON 文本，则兜底包装为 {"text": ...}。
    """
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "temperature": TEMPERATURE,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是一位专业的机器学习教学助手，擅长线性回归知识的讲解与学情分析。"
                    "请严格按照用户要求的 JSON 格式输出，不要输出任何多余内容。"
                ),
            },
            {"role": "user", "content": prompt},
        ],
    }

    try:
        resp = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        raw = resp.json()["choices"][0]["message"]["content"].strip()
    except requests.RequestException as e:
        return {"error": f"API请求失败: {str(e)}"}
    except (KeyError, IndexError) as e:
        return {"error": f"响应解析失败: {str(e)}"}

    # 尝试直接解析 JSON
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # 尝试提取 ```json ... ``` 代码块
    match = re.search(r"```(?:json)?\s*([\s\S]+?)```", raw)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 兜底：原文包装返回
    return {"text": raw}
