# LoRA 原理

## 基本思想

低秩适配（Low-Rank Adaptation，LoRA）是一种参数高效微调（PEFT）方法，由 Hu et al.（2021）提出。其核心观察是：大型预训练模型在适配下游任务时，权重的更新量具有**低内在秩**特性——即参数变化量可以用一个低秩矩阵来近似表达。

基于这一观察，LoRA 的策略是：**冻结预训练权重，在其旁路插入可训练的低秩分解矩阵**，推理时将两者叠加，训练时只对低秩矩阵计算梯度。

---

## 数学表达

对于预训练模型中某一权重矩阵：
$$
W_0 \in \mathbb{R}^{d \times k}
$$
全量微调会直接更新 $W_0$，得到新权重：
$$
W_0 + \Delta W
$$
LoRA 不直接更新 $W_0$，而是将更新量 $\Delta W$ 分解为两个低秩矩阵之积：
$$
\Delta W = B A
$$
其中：
$$
A \in \mathbb{R}^{r \times k}, \quad B \in \mathbb{R}^{d \times r}, \quad r \ll \min(d, k)
$$
$r$ 称为**秩（rank）**，是控制 LoRA 表达能力的核心超参数。

### 前向传播

设输入为 $x$，原始层输出为：
$$
h = W_0 x
$$
加入 LoRA 后：
$$
h = W_0 x + \Delta W x = W_0 x + B A x
$$
引入缩放因子 $\frac{\alpha}{r}$（$\alpha$ 为 `lora_alpha`）：
$$
h = W_0 x + \frac{\alpha}{r} B A x
$$
缩放因子的作用是在改变 $r$ 时保持更新量的数量级稳定，无需重新调整学习率。

### 初始化

训练开始时：

- 矩阵 $A$ 用随机高斯分布初始化
- 矩阵 $B$ 初始化为全零矩阵

这保证了训练初始阶段 

ΔW=BA=0

，模型行为与原始预训练模型完全一致。

---

## 参数量对比

以本项目中对 Qwen2-1.5B 的配置为例：

| 项目 | 数值 |
|---|---|
| 目标模块 | `q_proj`、`v_proj` |
| 秩 $r$ | 8 |
| `lora_alpha` $\alpha$ | 16 |
| 缩放因子 $\alpha/r$ | 2.0 |
| `lora_dropout` | 0.05 |

设某层 $d = k = 1536$（Qwen2-1.5B 的隐层维度），则：

- 原始权重参数量：$d \times k = 1536 \times 1536 \approx 2.36 \times 10^6$
- LoRA 新增参数量：$r \times k + d \times r = 8 \times 1536 + 1536 \times 8 = 24576 \approx 2.46 \times 10^4$

**可训练参数仅为原始权重的约 1.04%**，但已足以引导模型适配机器学习教学领域。

---

## QLoRA：结合 4-bit 量化

QLoRA（Quantized LoRA）在 LoRA 基础上引入 4-bit NF4 量化，进一步压缩显存占用：



QLoRA 引入 NF4 量化：


$$
W_0 \xrightarrow{\text{NF4}} \tilde{W}_0
$$

$$
\tilde{W}_0 \in \{q_1, q_2, \ldots, q_{16}\}^{d \times k}
$$


其中 NF4（NormalFloat4）是信息论意义上对正态分布数据最优的 4-bit 量化格式。前向传播时，
$$
W_0
$$
反量化为 FP32 后参与计算；反向传播时梯度仅流经低秩矩阵 $A$、$B$，不更新 $\tilde{W}_0$。

完整的 QLoRA 前向过程：

$$
h = W_0 x + \frac{\alpha}{r} B A x
$$
本项目配置中额外启用了**双重量化**（Double Quantization）：对量化常数本身再做量化，可额外节省约 $0.4$ bits/参数的显存开销。

---

## LoRA 的优势

| 对比维度 | 全量微调 | LoRA / QLoRA |
|---|---|---|
| 可训练参数量 | 全部（~15亿） | 极少（~数百万） |
| 显存需求 | >40 GB | 可在 8 GB 内完成 |
| 训练速度 | 慢 | 快（梯度只流经小矩阵） |
| 基座模型 | 被修改，无法复用 | 冻结，adapter 可单独存储 |
| adapter 文件大小 | — | ~4.2 MB（本项目） |
| 灾难性遗忘风险 | 高 | 低（基座权重不变） |

---

## 参考文献

> Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., ... & Chen, W. (2022). **LoRA: Low-Rank Adaptation of Large Language Models**. *ICLR 2022*. https://arxiv.org/abs/2106.09685

> Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). **QLoRA: Efficient Finetuning of Quantized LLMs**. *NeurIPS 2023*. https://arxiv.org/abs/2305.14314
