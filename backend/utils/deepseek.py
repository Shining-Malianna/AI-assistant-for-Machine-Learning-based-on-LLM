"""
utils/deepseek.py - DeepSeek API 客户端封装
使用 httpx.Client(trust_env=False) 禁用系统代理，避免 socks 代理错误
（参考 generate_kg.py 的实现方式）
"""
import os
import time
import logging
import httpx
from openai import OpenAI
from config import (
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
    DEEPSEEK_TIMEOUT, DEEPSEEK_MAX_RETRIES, DEEPSEEK_MAX_TOKENS
)

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 清除可能导致 socks 代理错误的环境变量（与 generate_kg.py 保持一致）
for _var in ("ALL_PROXY", "all_proxy", "HTTP_PROXY", "http_proxy",
             "HTTPS_PROXY", "https_proxy"):
    os.environ.pop(_var, None)

# 全局 DeepSeek 客户端实例（复用 HTTP 连接）
_client = OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL,
    http_client=httpx.Client(
        trust_env=False,  # 禁用系统代理
        timeout=DEEPSEEK_TIMEOUT  # 设置超时
    ),
)


def chat_completion(messages: list, temperature: float = 0.7,
                    max_tokens: int = None) -> str:
    """
    调用 DeepSeek Chat API (带重试机制)
    Args:
        messages: 消息列表，格式 [{"role": "system"/"user", "content": "..."}]
        temperature: 生成温度（0-1），越高越有创意
        max_tokens: 最大生成 token 数，默认使用配置值
    Returns:
        生成的文本内容
    Raises:
        Exception: API 调用失败时抛出
    """
    if max_tokens is None:
        max_tokens = DEEPSEEK_MAX_TOKENS

    last_error = None
    for attempt in range(DEEPSEEK_MAX_RETRIES):
        try:
            logger.info(f"DeepSeek API调用 (尝试 {attempt + 1}/{DEEPSEEK_MAX_RETRIES}), max_tokens={max_tokens}")

            response = _client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            content = response.choices[0].message.content.strip()
            logger.info(f"DeepSeek API调用成功, 返回内容长度: {len(content)} 字符")
            return content

        except Exception as e:
            last_error = e
            logger.warning(f"DeepSeek API调用失败 (尝试 {attempt + 1}/{DEEPSEEK_MAX_RETRIES}): {str(e)}")

            # 如果不是最后一次尝试,等待后重试(指数退避)
            if attempt < DEEPSEEK_MAX_RETRIES - 1:
                wait_time = 2 ** attempt  # 1秒, 2秒, 4秒
                logger.info(f"等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
            else:
                logger.error(f"DeepSeek API调用失败,已达最大重试次数: {str(e)}")

    # 所有重试都失败
    raise Exception(f"DeepSeek API调用失败(已重试{DEEPSEEK_MAX_RETRIES}次): {str(last_error)}")


def clean_html(text: str) -> str:
    """
    清理 DeepSeek 返回内容中可能存在的 markdown 代码块包裹
    确保返回纯 HTML 内容
    """
    text = text.strip()

    # 移除可能的 ```html ... ``` 或 ```HTML ... ``` 或 ``` ... ``` 包裹
    if text.startswith("```"):
        lines = text.split("\n")
        # 移除第一行（```html 或 ```HTML 或 ```）
        if lines:
            lines = lines[1:]
        # 移除最后的 ```
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    # 如果还有markdown代码块结束标记,移除它
    if text.endswith("```"):
        text = text[:-3].strip()

    return text


def validate_html(html: str) -> tuple[bool, str]:
    """
    验证HTML内容的完整性
    Args:
        html: HTML字符串
    Returns:
        (is_valid, error_message): 验证结果和错误信息
    """
    html_lower = html.lower().strip()

    # 检查是否以DOCTYPE开头
    if not html_lower.startswith("<!doctype"):
        return False, "HTML缺少DOCTYPE声明"

    # 检查是否有</html>结束标签
    if not html_lower.endswith("</html>"):
        return False, "HTML缺少结束标签</html>,可能被截断"

    # 检查基本结构
    if "<html" not in html_lower:
        return False, "HTML缺少<html>标签"

    if "<body" not in html_lower:
        return False, "HTML缺少<body>标签"

    return True, ""
