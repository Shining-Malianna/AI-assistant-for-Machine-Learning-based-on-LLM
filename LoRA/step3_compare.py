"""
step3_compare.py - LoRA 微调前后效果对比

固定三个问题，分别用基础模型和 LoRA 微调模型生成回答，并排打印对比。

用法：
    python3 LoRA/step3_compare.py
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel

# ── 配置 ─────────────────────────────────────────────────────────────────────
MODEL_NAME     = "/home/shiki/26graduate/models/qwen2-1.5b"
LORA_DIR       = "/home/shiki/26graduate/LoRA/lora_output_v5"
MAX_NEW_TOKENS = 300

# 固定三个问题，覆盖知识点解释、题目讲解、错误分析三种训练类型
QUESTIONS = [
    {
        "type": "知识点解释",
        "instruction": "什么是过拟合？如何解决？",
        "input": "",
    },
    {
        "type": "题目讲解",
        "instruction": "请讲解以下题目的解题思路和正确答案。",
        "input": (
            "题目：下列哪种方法可以有效缓解过拟合问题？\n"
            "选项：\n"
            "A. 增加模型复杂度\n"
            "B. 减少训练数据\n"
            "C. 添加 L2 正则化\n"
            "D. 提高学习率\n"
            "正确答案：C"
        ),
    },
    {
        "type": "错误分析",
        "instruction": "学生常犯错误：把逻辑回归当回归问题，为什么错？",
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


def print_divider(char="=", width=72):
    print(char * width)


def print_comparison(q_idx: int, q: dict, base_ans: str, lora_ans: str):
    print_divider()
    print(f"问题 {q_idx}【{q['type']}】")
    print(f"指令：{q['instruction']}")
    if q["input"]:
        print(f"输入：{q['input'][:80]}{'...' if len(q['input'])>80 else ''}")
    print()

    # 并排打印：微调前 | 微调后
    print("┌─ 微调前（基础模型）" + "─" * 20 + "┐")
    for line in base_ans.splitlines():
        print(f"│ {line}")
    print()

    print("└─ 微调后（LoRA v5）" + "─" * 21 + "┘")
    for line in lora_ans.splitlines():
        print(f"│ {line}")
    print()


# ── 主流程 ────────────────────────────────────────────────────────────────────

def main():
    print_divider()
    print("  Qwen2-1.5B  LoRA 微调前后对比")
    print(f"  模型路径：{MODEL_NAME}")
    print(f"  LoRA 路径：{LORA_DIR}")
    print_divider()

    # 加载量化配置（与训练脚本保持一致）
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
    print("    基础模型加载完成")

    # 生成基础模型回答
    print("\n生成基础模型回答...")
    base_answers = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"  问题 {i}/{len(QUESTIONS)}: {q['instruction'][:30]}...", end=" ", flush=True)
        ans = generate(base_model, tokenizer, q["instruction"], q["input"])
        base_answers.append(ans)
        print("完成")

    # 加载 LoRA 权重
    print("\n[2/2] 加载 LoRA 权重...")
    lora_model = PeftModel.from_pretrained(base_model, LORA_DIR)
    lora_model.eval()
    print("    LoRA 模型加载完成")

    # 生成 LoRA 回答
    print("\n生成 LoRA 微调后回答...")
    lora_answers = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"  问题 {i}/{len(QUESTIONS)}: {q['instruction'][:30]}...", end=" ", flush=True)
        ans = generate(lora_model, tokenizer, q["instruction"], q["input"])
        lora_answers.append(ans)
        print("完成")

    # 打印对比结果
    print("\n\n" + "=" * 72)
    print("  对比结果")
    print("=" * 72)
    for i, (q, base_ans, lora_ans) in enumerate(zip(QUESTIONS, base_answers, lora_answers), 1):
        print_comparison(i, q, base_ans, lora_ans)

    print_divider()
    print("对比完成")


if __name__ == "__main__":
    main()
