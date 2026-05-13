"""
step3_test_v6.py - LoRA v5 vs v6 效果对比测试

对比重点：v6 训练了 knowledge_points.detail 详解数据，
目标是回答更详细、结构更清晰。

测试问题覆盖：
  1. 知识点详解（v6 直接训练的类型）
  2. 通用知识问答（验证未退化）

用法：
    python3 LoRA/step3_test_v6.py
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel

# ── 配置 ─────────────────────────────────────────────────────────────────────
MODEL_NAME   = "/home/shiki/26graduate/models/qwen2-1.5b"
LORA_V5_DIR  = "/home/shiki/26graduate/LoRA/lora_output_v5"
LORA_V6_DIR  = "/home/shiki/26graduate/LoRA/lora_output_v6"
MAX_NEW_TOKENS = 512   # 提高上限，测试 v6 能否生成更长回答

QUESTIONS = [
    {
        "type": "知识点详解",
        "instruction": "请详细解释梯度下降优化。",
        "input": "",
    },
    {
        "type": "知识点详解",
        "instruction": "什么是过拟合与正则化？请结合核心思想和关键公式进行说明。",
        "input": "",
    },
    {
        "type": "知识点详解",
        "instruction": "支持向量机的核心内容是什么？",
        "input": "",
    },
    {
        "type": "通用问答",
        "instruction": "什么是过拟合？如何解决？",
        "input": "",
    },
]


# ── 工具函数 ──────────────────────────────────────────────────────────────────

def build_prompt(instruction: str, inp: str) -> str:
    if inp:
        return f"### 指令:\n{instruction}\n\n### 输入:\n{inp}\n\n### 回答:\n"
    return f"### 指令:\n{instruction}\n\n### 回答:\n"


def generate(model, tokenizer, instruction: str, inp: str) -> str:
    prompt = build_prompt(instruction, inp)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=True,
            temperature=0.7,
            top_p=0.9,
            repetition_penalty=1.1,
            pad_token_id=tokenizer.eos_token_id,
        )
    generated = output[0][inputs["input_ids"].shape[1]:]
    return tokenizer.decode(generated, skip_special_tokens=True).strip()


def divider(char="=", width=72):
    print(char * width)


def print_comparison(idx: int, q: dict, v5_ans: str, v6_ans: str):
    divider()
    print(f"问题 {idx}【{q['type']}】")
    print(f"指令：{q['instruction']}")
    print()

    print("── LoRA v5 回答 " + "─" * 55)
    print(v5_ans)
    print(f"\n（v5 字数：{len(v5_ans)}）")
    print()

    print("── LoRA v6 回答 " + "─" * 55)
    print(v6_ans)
    print(f"\n（v6 字数：{len(v6_ans)}）")
    print()


# ── 主流程 ────────────────────────────────────────────────────────────────────

def main():
    divider()
    print("  LoRA v5 vs v6 效果对比")
    print(f"  v5: {LORA_V5_DIR}")
    print(f"  v6: {LORA_V6_DIR}")
    print(f"  MAX_NEW_TOKENS: {MAX_NEW_TOKENS}")
    divider()

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float32,
    )

    print("\n[1/2] 加载基础模型...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token

    base_model = AutoModelForCausalLM.from_pretrained(
        MODEL_NAME,
        quantization_config=bnb_config,
        torch_dtype=torch.float32,
        device_map="auto",
        trust_remote_code=True,
    )
    base_model.eval()

    # 加载 v5
    print("\n加载 LoRA v5...")
    v5_model = PeftModel.from_pretrained(base_model, LORA_V5_DIR)
    v5_model.eval()

    print("生成 v5 回答...")
    v5_answers = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"  [{i}/{len(QUESTIONS)}] {q['instruction'][:40]}...", end=" ", flush=True)
        ans = generate(v5_model, tokenizer, q["instruction"], q["input"])
        v5_answers.append(ans)
        print(f"完成（{len(ans)}字）")

    # 切换到 v6：卸载 v5 adapter，加载 v6
    print("\n[2/2] 切换到 LoRA v6...")
    # 提取基础模型并加载 v6
    base_model_only = v5_model.base_model.model
    v6_model = PeftModel.from_pretrained(base_model_only, LORA_V6_DIR)
    v6_model.eval()

    print("生成 v6 回答...")
    v6_answers = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"  [{i}/{len(QUESTIONS)}] {q['instruction'][:40]}...", end=" ", flush=True)
        ans = generate(v6_model, tokenizer, q["instruction"], q["input"])
        v6_answers.append(ans)
        print(f"完成（{len(ans)}字）")

    # 打印对比
    print("\n\n" + "=" * 72)
    print("  对比结果")
    print("=" * 72)
    for i, (q, v5_ans, v6_ans) in enumerate(zip(QUESTIONS, v5_answers, v6_answers), 1):
        print_comparison(i, q, v5_ans, v6_ans)

    # 汇总
    divider()
    print("汇总：")
    for i, (q, v5_ans, v6_ans) in enumerate(zip(QUESTIONS, v5_answers, v6_answers), 1):
        diff = len(v6_ans) - len(v5_ans)
        sign = "+" if diff >= 0 else ""
        print(f"  问题{i}【{q['type']}】v5={len(v5_ans)}字 → v6={len(v6_ans)}字 ({sign}{diff})")
    divider()


if __name__ == "__main__":
    main()
