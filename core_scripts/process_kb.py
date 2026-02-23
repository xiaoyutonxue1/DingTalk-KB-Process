"""
钉钉大中台自动化清洗脚本 (Universal Knowledge Base Processor)
支持递归读取嵌套文件夹，保持原有分级结构，可自选清洗策略 (销售支持/行政制度)。
"""

import os
import re
import time
import shutil
from datetime import datetime
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# 加载 .env 环境变量
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

API_BASE = os.environ.get("IBTE_API_BASE", "https://chat.anay.asia/v1")
API_KEY = os.environ.get("IBTE_API_KEY", "")
MODEL_NAME = os.environ.get("KB_MODEL_NAME", "gemini-3-pro-preview")

client = OpenAI(
    base_url=API_BASE,
    api_key=API_KEY
)

# 读取两套 Prompt 字典
PROMPTS = {}
try:
    with open(Path(__file__).parent / "prompt_sales.md", "r", encoding="utf-8") as f:
        PROMPTS['sales'] = f.read()
    with open(Path(__file__).parent / "prompt_admin.md", "r", encoding="utf-8") as f:
        PROMPTS['admin'] = f.read()
except Exception as e:
    print(f"警告：无法读取Prompt文件: {e}")

# 自动归类规则类目列表（针对四大展会业务线生效）
SALES_CATEGORIES = [
    "1-公司与展会介绍",
    "2-销售政策与价格",
    "3-竞品对比分析",
    "4-销售技巧与话术",
    "5-运营支持",
    "6-培训资料",
    "7-数据库（结构化数据）",
    "8-其他待分类"
]

def auto_categorize_with_llm(filename: str, content: str, max_retries: int = 2) -> str:
    """截取内容开头让AI进行严谨的理解分类"""
    preview_content = content[:3000] if content else ""
    sys_prompt = (
        "你是一个专业的企业文档分类器。请认真阅读用户提供的【文件名】及【文档部分内容】，并严格计算它最符合以下哪个分类：\n"
        f"{', '.join(SALES_CATEGORIES)}\n\n"
        "要求：\n"
        "1. 你只能并且必须输出上面列表中的一项分类名称的准确原文，不要有任何多余的标点、前缀或解释。\n"
        "2. 如果完全无法判断，请输出 '8-其他待分类'。"
    )
    
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": f"文件名: {filename}\n内容片段:\n{preview_content}"}
                ],
                temperature=0.1  # 降低随机性确保固定分类词语输出
            )
            result = response.choices[0].message.content.strip()
            # 核对AI吐出的是否在列表里
            for cat in SALES_CATEGORIES:
                if cat in result:
                    return cat
            return "8-其他待分类"
            
        except Exception as e:
            time.sleep(2)
            
    return "8-其他待分类"

def append_to_log(kb_dir: Path, text: str):
    log_file = kb_dir / "_文件处理与移动日志.md"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {text}\n")

def get_all_supported_files(base_dir: Path):
    """递归获取所有支持解析的源文件，保持相对路径关系。
    """
    supported_exts = ['.txt', '.pdf', '.docx', '.pptx']
    files_to_process = []
    
    for root, dirs, files in os.walk(base_dir):
        
        for file in files:
            file_path = Path(root) / file
            if file_path.suffix.lower() in supported_exts:
                # 排除可能已经处理过的MD文件（简单粗暴排除带特定前缀的或者通过相对路径判断的最好）
                rel_path = file_path.relative_to(base_dir)
                files_to_process.append((file_path, rel_path))
                
    return files_to_process


def extract_text_from_file(filepath: Path) -> str:
    suffix = filepath.suffix.lower()
    if suffix == '.txt':
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    elif suffix == '.pdf':
        try:
            import pymupdf
            doc = pymupdf.open(filepath)
            return "\n".join([page.get_text() for page in doc])
        except ImportError:
            print("缺少 pdf 解析包，请运行 `pip install pymupdf`")
            return None
    elif suffix == '.docx':
        try:
            from docx import Document
            doc = Document(filepath)
            return "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            print("缺少 docx 解析包，请运行 `pip install python-docx`")
            return None
    elif suffix == '.pptx':
        try:
            from pptx import Presentation
            prs = Presentation(filepath)
            return "\n".join([shape.text for slide in prs.slides for shape in slide.shapes if hasattr(shape, "text")])
        except ImportError:
            print("缺少 pptx 解析包，请运行 `pip install python-pptx`")
            return None
    return None


def process_with_llm(content: str, filename: str, prompt_type: str, max_retries: int = 3) -> str:
    sys_prompt = PROMPTS.get(prompt_type, "你是一个数据清理助手，请将原文件改为Markdown，保留原意。")
    
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": f"文件名: {filename}\n\n内容:\n{content}"}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            error_msg = str(e)
            print(f"AI处理失败: {error_msg}")
            wait_match = re.search(r'wait (\d+)s', error_msg)
            if wait_match:
                wait_seconds = int(wait_match.group(1))
                print(f"  限流等待 {wait_seconds} 秒后重试... (尝试 {attempt + 1}/{max_retries})")
                time.sleep(wait_seconds + 5)
            elif attempt < max_retries - 1:
                print(f"  等待 30 秒后重试... (尝试 {attempt + 1}/{max_retries})")
                time.sleep(30)
            else:
                return None
    return None


def main():
    if not API_KEY:
        print("警告：未配置 API_KEY，请检查 .env。")
        return

    root_dir = Path(__file__).parent.parent
    
    # 扫描所有带“知识库”的文件夹
    kb_dirs = [d for d in root_dir.iterdir() if d.is_dir() and "知识库" in d.name]
    if not kb_dirs:
        print("未找到任何名为'某某知识库'的文件夹。")
        return
    
    print("=" * 50)
    print(" 潮域展览大中台 - 知识库自动清洗流水线")
    print("=" * 50)
    print("\n请选择要处理的知识库项目：")
    for idx, d in enumerate(kb_dirs):
        print(f"[{idx+1}] {d.name}")
        
    choice_idx = input(f"\n请输入序号 (1-{len(kb_dirs)}): ")
    try:
        selected_kb = kb_dirs[int(choice_idx)-1]
    except:
        print("输入无效。退出了。")
        return

    print("\n请选择该库的清洗策略：")
    print("[1] 业务展会类 (保留反对意见、产品竞品对比等)")
    print("[2] 行政制度类-AI小潮专版 (严抠数字、金额、审批流角色层级)")
    strategy_idx = input("请输入序号 (1或2): ")
    prompt_type = 'sales' if strategy_idx == '1' else 'admin'
    
    print("\n" + "-" * 40)
    print("【处理范围说明】")
    
    source_dir = selected_kb / "00-待处理文件夹"
    if not source_dir.exists():
        print(f"⚠️ 找不到待处理目录: {source_dir.relative_to(root_dir)}")
        print("-> 自动为您创建该目录...")
        source_dir.mkdir(parents=True, exist_ok=True)
        print("-> 💡 请将需要使用AI大模型清洗排版的 Word/PDF/PPT 文件，放入该目录后再运行本脚本。")
        print("-> 💡 那些不需要处理的原文件（如已整理好的规章制度等），请保留在原来知识库的分类文件夹中，不要移动到这里。")
        return
        
    print(f"✅ 锁定待处理区: {source_dir.relative_to(root_dir)}")
    print("-" * 40)
        
    print("\n开始扫描 [00-待处理文件夹] 层级...")
    files_to_process = get_all_supported_files(source_dir)
    
    print(f"总计找到 {len(files_to_process)} 个待清洗的办公文档。")
    if not files_to_process:
        return
        
    confirm = input("\n确认开始调用大模型处理并归档原文件吗？(y/n): ")
    if confirm.lower() != 'y': return
    
    append_to_log(selected_kb, f"🚀 开始新的批量处理任务，共发现 {len(files_to_process)} 个待洗稿文件。策略: {prompt_type}")
    
    for filepath, rel_path in files_to_process:
        print(f"\n-> 提取文件内容: {rel_path}")
        content = extract_text_from_file(filepath)
        if not content:
            print("  提取失败或不支持。跳过。")
            append_to_log(selected_kb, f"❌ 提取失败跳过: `{rel_path}`")
            continue
            
        print("  正在交由大模型重构...")
        md_content = process_with_llm(content, filepath.name, prompt_type)
        if md_content:
            # 判断分类文件夹
            if str(rel_path.parent) == '.':
                # 散落在待处理区根目录的
                if prompt_type == 'sales':
                    print("  [AI智脑] 正在阅读文件内容以判断分类归属...")
                    target_subfolder = auto_categorize_with_llm(filepath.name, content)
                    print(f"  [AI智脑] 判断结果:归入 -> {target_subfolder}")
                else:
                    target_subfolder = ""
            else:
                # 原本就放好了子文件夹的，保持结构
                target_subfolder = str(rel_path.parent)
                
            target_md_dir = selected_kb / target_subfolder
            target_md_dir.mkdir(parents=True, exist_ok=True)
            output_file = target_md_dir / f"{filepath.stem}.md"
            
            with open(output_file, 'w', encoding='utf-8') as mf:
                mf.write(md_content)
            print(f"  ✅ 完美输出MD至: {output_file.relative_to(root_dir)}")
            
            # 移动源文件归档
            archive_dir = selected_kb / "99-已处理源文件备份" / target_subfolder
            archive_dir.mkdir(parents=True, exist_ok=True)
            archive_path = archive_dir / filepath.name
            
            # 防止同名文件覆盖冲突
            if archive_path.exists():
                archive_path = archive_dir / f"{filepath.stem}_{int(time.time())}{filepath.suffix}"
                
            shutil.move(str(filepath), str(archive_path))
            print(f"  📦 原文件已归档至: 99-已处理源文件备份/{target_subfolder}")
            
            append_to_log(selected_kb, f"- ✅ `{filepath.name}` -> MD已存入 `{target_subfolder}` 目录。源文件已移至备份。")
        else:
            append_to_log(selected_kb, f"- ❌ AI重构失败: `{rel_path}`")

if __name__ == "__main__":
    main()
