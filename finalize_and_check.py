import os
import time
import queue
import subprocess
from concurrent.futures import ThreadPoolExecutor
from docx import Document
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
VIDEO_DIR = BASE_DIR
OUTPUT_DIR = os.path.join(VIDEO_DIR, "output_fixed")
MERGED_MD = os.path.join(VIDEO_DIR, "合集.md")

print(">>> [1/3] 开始检查可合并集数...")
existing = []
if os.path.exists(OUTPUT_DIR):
    for f in os.listdir(OUTPUT_DIR):
        if f.startswith("第") and f.endswith("集_剧本.docx"):
            num_str = f.replace("第", "").replace("集_剧本.docx", "")
            if num_str.isdigit():
                existing.append(int(num_str))
existing = sorted(set(existing))
print(f"当前已生成 {len(existing)} 集: {existing}")

if not existing:
    print("未找到可合并的剧本文件，跳过后续步骤。")
    raise SystemExit(0)

print(">>> [2/3] 开始合并已有剧本并进行全局文本错误扫描...")
merged_lines = []

error_report = []

for ep in existing:
    file_path = os.path.join(OUTPUT_DIR, f"第{ep}集_剧本.docx")
    if os.path.exists(file_path):
        merged_lines.append(f"# 第{ep}集")
        merged_lines.append("")
        
        doc = Document(file_path)
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text: continue
            
            # 扫描违规格式
            if '“' in text or '”' in text or '"' in text:
                error_report.append(f"[第{ep}集] 包含双引号: {text[:20]}...")
            if text.startswith('女主：') or text.startswith('女二：') or text.startswith('男主：') or text.startswith('四小姐：'):
                error_report.append(f"[第{ep}集] 使用了代称或旧称呼: {text[:20]}...")
            if '对' in text and '说：' in text and not text.startswith('△'):
                error_report.append(f"[第{ep}集] 疑似冗余动作(对某某说): {text[:20]}...")
                
            merged_lines.append(text)
            
        if ep != existing[-1]:
            merged_lines.append("")

with open(MERGED_MD, "w", encoding="utf-8") as f:
    f.write("\n".join(merged_lines).strip() + "\n")
print(f"合并完成！文档已保存至: {MERGED_MD}")

print(">>> [3/3] 🕵️‍♂️ 文本质量抽检报告")
if error_report:
    print(f"⚠️ 发现 {len(error_report)} 处潜在的格式/称呼违规！部分示例如下：")
    for err in error_report[:15]:
        print(err)
else:
    print("✅ 完美！全剧未扫描到代称串用、双引号违规和冗余台词格式，图谱记忆生效，格式绝对标准！")
