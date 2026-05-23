import os
import sys
import time
import google.generativeai as genai
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from dotenv import load_dotenv

load_dotenv("/Users/lingsuimengxuan/短剧/逆天萌宝拆解/.env")
api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    print("缺少 GEMINI_API_KEY")
    sys.exit(1)
genai.configure(api_key=api_key)

VIDEO_DIR = "/Users/lingsuimengxuan/短剧/20-离婚后我带女儿走向人生巅峰（79集）"
OUTPUT_DIR = os.path.join(VIDEO_DIR, "output_fixed")
os.makedirs(OUTPUT_DIR, exist_ok=True)

def create_word_doc(content, file_path):
    doc = Document()
    doc.styles['Normal'].font.name = 'SimSun'
    doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), 'SimSun')
    doc.styles['Normal'].font.size = Pt(12)
    doc.styles['Normal'].font.color.rgb = None
    for line in content.split('\n'):
        if line.strip():
            doc.add_paragraph(line.strip())
    doc.save(file_path)

def generate_script(ep_num):
    video_path = os.path.join(VIDEO_DIR, f"{ep_num}.mp4")
    if not os.path.exists(video_path): return False
    file_path = os.path.join(OUTPUT_DIR, f"第{ep_num}集_剧本.docx")
    if os.path.exists(file_path): return True
    
    video_file = None
    for attempt in range(3):
        try:
            video_file = genai.upload_file(path=video_path)
            break
        except:
            time.sleep(5)
    if not video_file: return False
    
    while video_file.state.name == "PROCESSING":
        time.sleep(5)
        try:
            video_file = genai.get_file(video_file.name)
        except:
            time.sleep(5)
            
    if video_file.state.name == "FAILED": return False
        
    system_instruction = """
    你是一个影视剧本大师。严格遵循以下铁律进行剧本拆解：
    1. 场景标头严格格式：每个新场景两行。第一行 `场景X：[内外景][地点][时间]`，第二行 `出场人物：甲，乙，丙`。
    2. 所有的环境描写、光影变化、人物动作与生动神态，开头必须加 `△` 符号，描述极度细致生动！
    3. 绝对客观，彻底封杀心理活动描写。
    4. 台词格式极简：直接使用 `人物名字：台词` 即可。绝不要加双引号和方括号！
    5. 【最高优先级·角色连贯性图谱】：请严格依据以下人物设定进行识别和命名，绝不允许张冠李戴或使用“女主/女二”等代称！
       - **黎初**：女主。黎明集团的千金，四小姐（大哥黎晨、二哥黎宇泽、三哥黎锦城）。隐瞒身份嫁入沈家受尽屈辱。
       - **沈淮青**：男主（前夫）。沈氏医院院长。
       - **沈清瑶**：男主沈淮青的妹妹（前小姑子）。不要把她误认为是特助。
       - **夏小姐**：女二/小三（与沈淮青有染的绿茶）。
       - **谭特助**：黎初（或者黎家哥哥们）身边的特助，是职场人士，不要与沈清瑶（妹妹）搞混。
       （如果你无法百分百确定杂鱼角色姓名，请用“保镖甲、男青年乙”代替，但对于图谱中的核心人物必须一字不差地匹配！）
    """
    prompt = f"按照铁律，详细拆解该短剧（第{ep_num}集）。必须严格参照【角色连贯性图谱】纠正人物名称。"
    
    model = genai.GenerativeModel('gemini-3.1-pro-preview', system_instruction=system_instruction)
    try:
        response = model.generate_content([video_file, prompt], generation_config=genai.types.GenerationConfig(temperature=0.2, max_output_tokens=8192))
        create_word_doc(response.text, file_path)
        return True
    except:
        return False
    finally:
        try: genai.delete_file(video_file.name)
        except: pass

if __name__ == "__main__":
    for ep in range(1, 80):
        print(f"处理 第{ep}集 ...")
        generate_script(ep)
        time.sleep(15)
