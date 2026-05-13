"""
step2_train_v6.py - 在 lora_output_v5 基础上继续训练（第六版）

目标：让模型回答更加详细，知识点解释更完整、结构清晰。

策略：
  - 以 lora_output_v5 的 LoRA adapter 为起点，加载已有的微调权重继续训练
  - 训练数据：train_data_v3.jsonl（246条，来自 knowledge_points.detail，回答详细）
  - 适当提高 MAX_LENGTH 以容纳长回答，使模型学会生成详细内容
  - 降低学习率，防止在已有权重上过度偏移（灾难性遗忘）

关键改动（相对于 step2_train.py / v5）：
  1. 基础模型改为加载 lora_output_v5（在已有 adapter 基础上继续训练）
  2. MAX_LENGTH 从 640 提高到 1024，适配 detail 的长回答
  3. learning_rate 从 5e-5 降低到 2e-5，精调不偏移
  4. num_train_epochs=5（数据量少，多训几轮）
  5. 输出目录：lora_output_v6

用法：
  python3 LoRA/step2_train_v6.py
"""

import json
import os
import torch
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig,
    TrainingArguments,
    Trainer,
    DataCollatorForSeq2Seq,
)
from peft import LoraConfig, get_peft_model, TaskType, PeftModel

# ── 路径配置 ──────────────────────────────────────────────────────────────
BASE_MODEL_PATH  = os.getenv("LORA_MODEL_PATH", "./models/qwen2-1.5b")
PREV_LORA_PATH   = os.getenv("LORA_ADAPTER_PATH", "./LoRA/lora_output_v5")
DATA_PATH        = os.path.join(os.path.dirname(__file__), "train_data_v3.jsonl")
OUTPUT_DIR       = os.path.join(os.path.dirname(__file__), "lora_output_v6")

# 提高 MAX_LENGTH 以容纳 detail 的长回答（平均1109字符，约500~600 tokens）
MAX_LENGTH       = 1024

# ── 1. 加载数据 ───────────────────────────────────────────────────────────
def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

raw = load_jsonl(DATA_PATH)
dataset = Dataset.from_list(raw)
print(f"数据集大小: {len(dataset)} 条")

# ── 2. Tokenizer ──────────────────────────────────────────────────────────
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_PATH, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token
tokenizer.padding_side = "right"

def tokenize(example):
    inst = example.get("instruction", "")
    inp  = example.get("input", "")
    out  = example.get("output", "")

    if inp:
        prompt = f"### 指令:\n{inst}\n\n### 输入:\n{inp}\n\n### 回答:\n"
    else:
        prompt = f"### 指令:\n{inst}\n\n### 回答:\n"

    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    output_ids = tokenizer(out + tokenizer.eos_token, add_special_tokens=False)["input_ids"]

    # 超长时优先保留 prompt，截断 output（但尽量保留更多输出）
    if len(prompt_ids) + len(output_ids) > MAX_LENGTH:
        output_ids = output_ids[:MAX_LENGTH - len(prompt_ids)]

    input_ids = prompt_ids + output_ids
    # 仅对 output 部分计算 loss
    labels = [-100] * len(prompt_ids) + output_ids[:]

    return {
        "input_ids": input_ids,
        "attention_mask": [1] * len(input_ids),
        "labels": labels,
    }

tokenized = dataset.map(tokenize, remove_columns=dataset.column_names)
print(f"Tokenization 完成，平均长度: {sum(len(x['input_ids']) for x in tokenized) // len(tokenized)} tokens")

# ── 3. 加载基础模型（4bit 量化）────────────────────────────────────────────
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float32,  # fp32计算，GTX1080稳定
)

print(f"加载基础模型: {BASE_MODEL_PATH}")
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_PATH,
    quantization_config=bnb_config,
    torch_dtype=torch.float32,
    device_map="auto",
    trust_remote_code=True,
)
model.config.use_cache = False

# ── 4. 加载上一版 LoRA 权重，在其基础上继续训练 ──────────────────────────────
print(f"加载已有 LoRA adapter: {PREV_LORA_PATH}")
model = PeftModel.from_pretrained(model, PREV_LORA_PATH, is_trainable=True)

# 启用梯度和梯度检查点
model.enable_input_require_grads()
model.gradient_checkpointing_enable()
model.print_trainable_parameters()

# ── 5. 训练参数 ───────────────────────────────────────────────────────────
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=5,                # 数据量少（246条），多训几轮强化记忆
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
    learning_rate=2e-5,                # 比 v5 的 5e-5 更低，精调防止灾难性遗忘
    fp16=False,                        # GTX1080 稳定性
    max_grad_norm=0.3,
    logging_steps=10,
    save_strategy="epoch",
    optim="paged_adamw_8bit",
    report_to="none",
    dataloader_num_workers=0,
    gradient_checkpointing=True,
)

# ── 6. 训练 ───────────────────────────────────────────────────────────────
class PatchedTrainer(Trainer):
    def floating_point_ops(self, inputs):
        return 0

trainer = PatchedTrainer(
    model=model,
    args=training_args,
    train_dataset=tokenized,
    data_collator=DataCollatorForSeq2Seq(tokenizer, pad_to_multiple_of=8, return_tensors="pt"),
)

print(f"\n开始训练（在 lora_output_v5 基础上继续，目标：回答更详细）")
print(f"数据：{DATA_PATH}（{len(dataset)} 条知识点详解）")
print(f"输出：{OUTPUT_DIR}")
print(f"MAX_LENGTH={MAX_LENGTH}, lr={training_args.learning_rate}, epochs={training_args.num_train_epochs}\n")

trainer.train()

# ── 7. 保存 LoRA 权重 ─────────────────────────────────────────────────────
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"\nLoRA 权重已保存至 {OUTPUT_DIR}")
