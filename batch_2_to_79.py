print(">>> [INIT] 正在加载模块...")
import os
import sys
import time
from datetime import datetime
import google.generativeai as genai
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from dotenv import load_dotenv
print(">>> [INIT] 模块加载完成。")

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
use_openrouter = os.environ.get("USE_OPENROUTER", "").strip().lower() in {"1", "true", "yes"}
if use_openrouter:
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("缺少 OPENROUTER_API_KEY，请检查 .env 配置")
        sys.exit(1)
    openrouter_base = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    genai.configure(api_key=api_key, client_options={"api_endpoint": openrouter_base})
else:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("缺少 GEMINI_API_KEY，请检查 .env 配置")
        sys.exit(1)
    genai.configure(api_key=api_key)

VIDEO_DIR = BASE_DIR
OUTPUT_DIR = os.path.join(VIDEO_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def create_word_doc(content, file_path):
    doc = Document()
    doc.styles['Normal'].font.name = 'SimSun'
    doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    doc.styles['Normal'].font.size = Pt(12)
    doc.styles['Normal'].font.color.rgb = None # default black
    for line in content.split('\n'):
        if line.strip():
            doc.add_paragraph(line.strip())
    doc.save(file_path)

def generate_script(ep_num):
    video_path = os.path.join(VIDEO_DIR, f"{ep_num}.mp4")
    
    if not os.path.exists(video_path):
        print(f"[{ep_num}] 找不到视频文件: {video_path}")
        return False
    
    file_path = os.path.join(OUTPUT_DIR, f"第{ep_num}集_剧本.docx")
    if os.path.exists(file_path):
        print(f"[{ep_num}] 剧本已存在，跳过。")
        return True
    
    print(f"[{ep_num}] 上传视频...")
    max_retries = 3
    video_file = None
    for attempt in range(max_retries):
        try:
            video_file = genai.upload_file(path=video_path)
            break
        except Exception as e:
            print(f"[{ep_num}] 上传失败 (尝试 {attempt+1}/{max_retries}): {e}")
            if attempt == max_retries - 1:
                return False
            time.sleep(5)
            
    if not video_file:
        return False
    
    print(f"[{ep_num}] 视频处理中...")
    while video_file.state.name == "PROCESSING":
        time.sleep(5)
        try:
            video_file = genai.get_file(video_file.name)
        except Exception as e:
            time.sleep(5)
            
    if video_file.state.name == "FAILED":
        print(f"[{ep_num}] 视频处理失败。")
        return False
        
    print(f"[{ep_num}] 生成剧本中...")
    system_instruction = """
    你是一个影视剧本大师。严格遵循以下铁律进行剧本拆解：
    1. 场景标头严格格式：每个新场景两行。第一行 `场景X：[内外景][地点][时间]`，第二行 `出场人物：甲，乙，丙`。
    2. 所有的环境描写、光影变化、人物动作与生动神态，开头必须加 `△` 符号，描述极度细致生动！
    3. 绝对客观，彻底封杀心理活动描写（如“试图看清”、“内心觉得”），仅描写客观视听事实。
    4. 台词格式极简：不要写谁对谁说，直接使用 `人物名字：台词` 即可。台词内容绝对不要加双引号！人物名字不要加方括号！
    5. 画外音标为 `甲(画外音)：` 或 `画外音：`。
    6. 角色连贯性：请仔细观察人物外貌特征，确保人物名称在整集中准确一致，若不知具体姓名可用代号（如 男主、女主、小女孩）。本剧题材为《离婚后我带女儿走向人生巅峰》。
    """
    prompt = f"按照铁律，详细拆解该短剧（第{ep_num}集）。特别强化△场景环境、光影的描写。"
    
    model = genai.GenerativeModel(
        model_name='gemini-3.1-pro-preview',
        system_instruction=system_instruction
    )
    
    try:
        response = model.generate_content(
            [video_file, prompt],
            generation_config=genai.types.GenerationConfig(
                temperature=0.2,
                max_output_tokens=8192,
            )
        )
        script_content = response.text
        print(f"[{ep_num}] 生成成功，正在写入 Word...")
        create_word_doc(script_content, file_path)
        print(f"[{ep_num}] 文档已保存至: {file_path}")
        return True
    except Exception as e:
        print(f"[{ep_num}] 生成失败: {e}")
        return False
    finally:
        try:
            genai.delete_file(video_file.name)
        except:
            pass

if __name__ == "__main__":
    mp4_files = [f for f in os.listdir(VIDEO_DIR) if f.lower().endswith(".mp4")]
    episodes = []
    for f in mp4_files:
        stem = os.path.splitext(f)[0]
        if stem.isdigit():
            episodes.append(int(stem))
    episodes = sorted(set(episodes))

    if not episodes:
        print("未找到可处理的 mp4 文件（文件名应为数字，如 1.mp4）")
        sys.exit(0)

    print(f"开始批量处理 {len(episodes)} 集: {episodes}")
    for ep in episodes:
        print(f"\n--- 开始处理第 {ep} 集 ---")
        generate_script(ep)
        print(f"[{ep}] 处理结束，执行15秒安全冷却 (防止API 429超限)...")
        time.sleep(15)
    print("\n=== 拆解任务执行完毕！ ===")
