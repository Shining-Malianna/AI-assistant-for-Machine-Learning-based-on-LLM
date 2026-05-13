"""
services/lora_chat_service.py - LoRA 微调模型推理服务

加载 Qwen2-1.5B + LoRA 权重，对学生问题直接生成回答。
模型在首次调用时懒加载，之后常驻内存复用。
"""

import os
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel

MODEL_PATH = os.getenv("LORA_MODEL_PATH", "./models/qwen2-1.5b")
LORA_PATH  = os.getenv("LORA_ADAPTER_PATH", "./LoRA/lora_output_v5")
MAX_NEW_TOKENS = 512

# 模块级单例，避免每次请求重复加载
_tokenizer = None
_model = None


def _load_model():
    global _tokenizer, _model
    if _model is not None:
        return

    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float32,
    )
    _tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, trust_remote_code=True)
    _tokenizer.pad_token = _tokenizer.eos_token

    base = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        quantization_config=bnb,
        torch_dtype=torch.float32,
        device_map="auto",
        trust_remote_code=True,
    )
    _model = PeftModel.from_pretrained(base, LORA_PATH)
    _model.eval()


def lora_chat(question: str, history_ctx: list[dict]) -> tuple[str, list[str]]:
    """
    Args:
        question:    用户本轮问题
        history_ctx: 多轮历史（此模式下作为上下文拼入 prompt）
    Returns:
        (answer_text, [])  LoRA 模式不返回知识点来源
    """
    _load_model()

    # 将最近 3 轮历史拼入 prompt 提供上下文
    history_text = ""
    for msg in history_ctx[-6:]:
        role_label = "学生" if msg["role"] == "user" else "助教"
        history_text += f"{role_label}：{msg['content']}\n"

    if history_text:
        inst = f"你是机器学习课程AI助教，请根据对话历史回答学生的最新问题。\n\n对话历史：\n{history_text}"
    else:
        inst = "你是机器学习课程AI助教，请回答以下问题。"

    prompt = f"### 指令:\n{inst}\n\n### 输入:\n{question}\n\n### 回答:\n"

    inputs = _tokenizer(prompt, return_tensors="pt").to(_model.device)
    with torch.no_grad():
        output = _model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1,
            pad_token_id=_tokenizer.eos_token_id,
        )
    generated = output[0][inputs["input_ids"].shape[1]:]
    answer = _tokenizer.decode(generated, skip_special_tokens=True).strip()

    return answer, []
