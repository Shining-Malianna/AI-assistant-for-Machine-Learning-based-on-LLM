"""
任务二：QLoRA 微调
依赖：pip install transformers peft bitsandbytes datasets accelerate

注意：ollama 存储的是 GGUF 格式，transformers 无法直接加载。
MODEL_NAME 需要指向 HuggingFace 格式的权重目录。

选项A（推荐）：从 HuggingFace 下载
  huggingface-cli download Qwen/Qwen2-7B-Instruct --local-dir /home/shiki/26graduate/models/qwen2-7b

选项B：用 llama.cpp 将 GGUF 转回 HF 格式（较复杂，不推荐）

下载完成后将 MODEL_NAME 改为本地路径即可。
"""
import json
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
from peft import LoraConfig, get_peft_model, TaskType

# ── 路径配置 ──────────────────────────────────────────────────────────────
MODEL_NAME  = "/home/shiki/26graduate/models/qwen2-1.5b"  # HF格式本地路径（见文件头注释）

DATA_PATH   = "/home/shiki/26graduate/LoRA/train_data_v2.jsonl"
OUTPUT_DIR  = "/home/shiki/26graduate/LoRA/lora_output_v5"
MAX_LENGTH  = 640

# ── 1. 加载数据 ───────────────────────────────────────────────────────────
def load_jsonl(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

raw = load_jsonl(DATA_PATH)
dataset = Dataset.from_list(raw)
print(f"数据集大小: {len(dataset)}")

# ── 2. Tokenizer ──────────────────────────────────────────────────────────
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, trust_remote_code=True)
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

    # 分别 tokenize prompt 和 output，避免 BPE 边界导致 prompt_len 偏移
    prompt_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    output_ids = tokenizer(out + tokenizer.eos_token, add_special_tokens=False)["input_ids"]

    # 超长时保留 prompt，截断 output
    if len(prompt_ids) + len(output_ids) > MAX_LENGTH:
        output_ids = output_ids[:MAX_LENGTH - len(prompt_ids)]

    input_ids = prompt_ids + output_ids
    # prompt 部分 labels 全为 -100，只对 output 部分计算 loss
    labels = [-100] * len(prompt_ids) + output_ids[:]

    return {
        "input_ids": input_ids,
        "attention_mask": [1] * len(input_ids),
        "labels": labels,
    }

tokenized = dataset.map(tokenize, remove_columns=dataset.column_names)

# ── 3. 模型（4bit 量化）────────────────────────────────────────────────────
bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_use_double_quant=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float32,  # fp32计算，消除GTX1080上的NaN
)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    quantization_config=bnb_config,
    torch_dtype=torch.float32,
    device_map="auto",
    trust_remote_code=True,
)
model.config.use_cache = False
model.enable_input_require_grads()
model.gradient_checkpointing_enable()

# ── 4. LoRA 配置 ──────────────────────────────────────────────────────────
lora_config = LoraConfig(
    task_type=TaskType.CAUSAL_LM,
    r=8,
    lora_alpha=16,
    target_modules=["q_proj", "v_proj"],
    lora_dropout=0.05,
    bias="none",
)
model = get_peft_model(model, lora_config)
model.print_trainable_parameters()

# ── 5. 训练参数 ───────────────────────────────────────────────────────────
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    num_train_epochs=3,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=8,
    learning_rate=5e-5,        # 原 2e-4 → 降低4倍，防止 FP16 溢出
    fp16=False,                # 关闭 FP16，LoRA 参数以 FP32 更新，GTX1080 更稳定
    max_grad_norm=0.3,         # 梯度裁剪，防止单步梯度爆炸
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

trainer.train()

# ── 7. 保存 LoRA 权重 ─────────────────────────────────────────────────────
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print(f"LoRA 权重已保存至 {OUTPUT_DIR}")
