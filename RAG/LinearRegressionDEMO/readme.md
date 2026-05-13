🚀 Step 1：安装依赖
pip install pymupdf pytesseract pillow
pip install sentence-transformers faiss-cpu
sudo apt install tesseract-ocr -y

👉 如果是中文：

sudo apt install tesseract-ocr-chi-sim -y
🚀 Step 2：PDF → OCR文本（关键）
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io

pdf_path = "/home/shiki/ml_sources/zzh.pdf"

doc = fitz.open(pdf_path)

texts = []

# 页码 53-67（注意从0开始）
for page_num in range(52, 67):
    page = doc[page_num]
    
    # 转成图片
    pix = page.get_pixmap()
    img = Image.open(io.BytesIO(pix.tobytes()))
    
    # OCR识别（中文+英文）
    text = pytesseract.image_to_string(img, lang="chi_sim+eng")
    
    texts.append(text)

full_text = "\n".join(texts)

print(full_text[:1000])  # 查看效果
🧠 关于“数学公式”的处理

扫描版 OCR 会变成：

y = w x + b
→ 可能变成
y = w x + b（还行）
或
y = w x+b（格式混乱）

👉 建议策略（毕业设计够用）：

不强求 LaTeX 还原
保留原始文本即可
后续靠 LLM（Qwen）理解上下文
🚀 Step 3：文本清洗
import re

def clean_text(text):
    text = re.sub(r'\n+', '\n', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

cleaned_text = clean_text(full_text)
🚀 Step 4：文本切块（重点）

👉 推荐：按语义 + 长度切块

def chunk_text(text, chunk_size=400, overlap=50):
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap
        
    return chunks

chunks = chunk_text(cleaned_text)

print("chunk数量:", len(chunks))
print(chunks[0])
🚀 Step 5：向量化（Embedding）
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

embeddings = model.encode(chunks, show_progress_bar=True)
🚀 Step 6：存入 FAISS
import faiss
import numpy as np

dim = embeddings.shape[1]
index = faiss.IndexFlatL2(dim)

index.add(np.array(embeddings))

print("向量库大小:", index.ntotal)
🚀 Step 7：测试检索
query = "什么是线性回归"
query_vec = model.encode([query])

D, I = index.search(query_vec, k=3)

for i in I[0]:
    print("相关内容：", chunks[i])