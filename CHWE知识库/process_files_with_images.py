"""
知识库文件处理脚本（增强版 - 支持图片提取）
使用AI将源文件处理成知识库友好格式，同时提取并保留关键图片

使用方法:
1. 确保本地API服务运行在 http://127.0.0.1:8045
2. 运行: python process_files_with_images.py
"""

import os
import io
import hashlib
from pathlib import Path
from openai import OpenAI

# API配置
client = OpenAI(
    base_url="http://127.0.0.1:8045/v1",
    api_key="sk-01807e8834b84567a7e1d6b9792a324a"
)

# 路径配置 - 根据项目修改这里
PROJECT_NAME = "IGHE"  # 修改为 CHWE、IBTE 等
BASE_DIR = Path(rf"c:\Users\24561\Desktop\潮域展览\数据管理部\钉钉知识库\{PROJECT_NAME}知识库")
SOURCE_DIR = BASE_DIR / "0-源文件"
IMAGES_DIR = BASE_DIR / "images"  # 图片统一存放目录

# 图片尺寸阈值（小于此尺寸的图片会被跳过，避免提取图标等小图）
MIN_IMAGE_WIDTH = 100
MIN_IMAGE_HEIGHT = 100

# 文件分类映射
FILE_CATEGORY_RULES = {
    "1-公司与展会介绍": ["宣传册", "项目介绍", "招展函", "参展商手册", "介绍"],
    "2-销售政策与价格": ["价格", "政策", "报价", "商业规则"],
    "3-竞品对比分析": ["对比", "竞品", "竞争"],
    "4-销售技巧与话术": ["话术", "技巧", "3M", "反对意见"],
    "5-运营支持": ["运营", "物流", "结算", "搭建"],
    "6-培训资料": ["培训", "展后总结", "汇报", "展后报告", "分工", "销售"],
    "7-数据库": ["市场调研", "市场调查", "市场考察", "五讲", "资源表"]
}

# 数据清理提示词（包含图片处理说明）
CLEANUP_PROMPT = """
# AI数据清理提示词（知识库专用 - 支持图片）

## 角色定位
你是一位专业的数据清理专家，负责将原始文档清理并转换为高质量的Markdown格式。

## 核心任务
对输入的原始文本进行清洗和结构化处理，**尽可能保留原文内容**，转换为易于知识库检索的Markdown格式。

## 图片处理说明
文档中的图片已被提取并保存，会以 `[图片: 图片文件名]` 的占位符形式出现在文本中。
请在输出的Markdown中，将这些占位符转换为标准的Markdown图片语法：
- 输入: `[图片: example_001.png]`
- 输出: `![相关描述](../images/example_001.png)`

为每张图片添加简短但有意义的描述（根据上下文推断图片内容）。

## 核心原则
1. **原文优先**：尽可能保留原始文本内容
2. **反对意见和处理内容完整保留**
3. **检索友好**：补充关键词、同义词、问题变体
4. **图片保留**：将图片占位符转换为Markdown图片语法

## 输出格式
```markdown
# [文档标题]

**标签**：相关标签
**关键词**：核心关键词、同义词
**适用场景**：使用场景

---

## [章节标题]

[内容...]

![图片描述](../images/图片文件名.png)

[更多内容...]
```

请处理以下内容：

---
"""


def get_file_category(filename: str) -> str:
    """根据文件名判断应该归类到哪个目录"""
    filename_lower = filename.lower()
    for category, keywords in FILE_CATEGORY_RULES.items():
        for keyword in keywords:
            if keyword in filename_lower:
                return category
    return "1-公司与展会介绍"


def extract_images_from_pdf(filepath: Path, output_dir: Path) -> list:
    """从PDF中提取图片"""
    images_info = []
    try:
        import pymupdf
        doc = pymupdf.open(filepath)
        img_count = 0
        
        for page_num, page in enumerate(doc):
            image_list = page.get_images(full=True)
            
            for img_index, img in enumerate(image_list):
                xref = img[0]
                try:
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    image_ext = base_image["ext"]
                    
                    # 检查图片尺寸
                    width = base_image.get("width", 0)
                    height = base_image.get("height", 0)
                    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
                        continue
                    
                    # 生成唯一文件名
                    img_count += 1
                    img_filename = f"{filepath.stem}_{img_count:03d}.{image_ext}"
                    img_path = output_dir / img_filename
                    
                    # 保存图片
                    with open(img_path, "wb") as f:
                        f.write(image_bytes)
                    
                    images_info.append({
                        "filename": img_filename,
                        "page": page_num + 1,
                        "index": img_index + 1
                    })
                except Exception as e:
                    continue
        
        doc.close()
    except ImportError:
        print("  警告: 请安装 pymupdf: pip install pymupdf")
    except Exception as e:
        print(f"  提取PDF图片失败: {e}")
    
    return images_info


def extract_images_from_pptx(filepath: Path, output_dir: Path) -> list:
    """从PPTX中提取图片"""
    images_info = []
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
        
        prs = Presentation(filepath)
        img_count = 0
        
        for slide_num, slide in enumerate(prs.slides):
            for shape in slide.shapes:
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    try:
                        image = shape.image
                        image_bytes = image.blob
                        image_ext = image.ext
                        
                        # 检查尺寸（PPTX中的shape有宽高属性）
                        width = shape.width.emu / 914400  # 转换为英寸再判断
                        height = shape.height.emu / 914400
                        if width < 1 or height < 1:  # 小于1英寸的跳过
                            continue
                        
                        img_count += 1
                        img_filename = f"{filepath.stem}_{img_count:03d}.{image_ext}"
                        img_path = output_dir / img_filename
                        
                        with open(img_path, "wb") as f:
                            f.write(image_bytes)
                        
                        images_info.append({
                            "filename": img_filename,
                            "slide": slide_num + 1
                        })
                    except Exception as e:
                        continue
    except ImportError:
        print("  警告: 请安装 python-pptx: pip install python-pptx")
    except Exception as e:
        print(f"  提取PPTX图片失败: {e}")
    
    return images_info


def extract_images_from_docx(filepath: Path, output_dir: Path) -> list:
    """从DOCX中提取图片"""
    images_info = []
    try:
        from docx import Document
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        
        doc = Document(filepath)
        img_count = 0
        
        for rel in doc.part.rels.values():
            if "image" in rel.target_ref:
                try:
                    image_data = rel.target_part.blob
                    image_ext = rel.target_ref.split('.')[-1]
                    
                    # 简单的尺寸检查（通过文件大小）
                    if len(image_data) < 5000:  # 小于5KB的跳过
                        continue
                    
                    img_count += 1
                    img_filename = f"{filepath.stem}_{img_count:03d}.{image_ext}"
                    img_path = output_dir / img_filename
                    
                    with open(img_path, "wb") as f:
                        f.write(image_data)
                    
                    images_info.append({
                        "filename": img_filename
                    })
                except Exception as e:
                    continue
    except ImportError:
        print("  警告: 请安装 python-docx: pip install python-docx")
    except Exception as e:
        print(f"  提取DOCX图片失败: {e}")
    
    return images_info


def extract_text_and_images(filepath: Path, images_dir: Path) -> tuple:
    """提取文本和图片，返回 (文本内容, 图片信息列表)"""
    suffix = filepath.suffix.lower()
    text = ""
    images = []
    
    # 确保图片目录存在
    images_dir.mkdir(parents=True, exist_ok=True)
    
    if suffix == '.txt' or suffix == '.md':
        with open(filepath, 'r', encoding='utf-8') as f:
            text = f.read()
    
    elif suffix == '.pdf':
        try:
            import pymupdf
            doc = pymupdf.open(filepath)
            for page in doc:
                text += page.get_text()
            doc.close()
        except ImportError:
            print("  请安装 pymupdf: pip install pymupdf")
            return None, []
        
        images = extract_images_from_pdf(filepath, images_dir)
    
    elif suffix == '.docx':
        try:
            from docx import Document
            doc = Document(filepath)
            text = "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            print("  请安装 python-docx: pip install python-docx")
            return None, []
        
        images = extract_images_from_docx(filepath, images_dir)
    
    elif suffix == '.pptx':
        try:
            from pptx import Presentation
            prs = Presentation(filepath)
            text_parts = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text_parts.append(shape.text)
            text = "\n".join(text_parts)
        except ImportError:
            print("  请安装 python-pptx: pip install python-pptx")
            return None, []
        
        images = extract_images_from_pptx(filepath, images_dir)
    
    else:
        print(f"  不支持的文件类型: {suffix}")
        return None, []
    
    return text, images


def insert_image_placeholders(text: str, images: list) -> str:
    """在文本中插入图片占位符（用于AI处理）"""
    if not images:
        return text
    
    # 在文本末尾添加图片列表
    image_section = "\n\n---\n## 文档包含的图片\n\n"
    for img in images:
        image_section += f"[图片: {img['filename']}]\n"
    
    return text + image_section


def process_file_with_ai(content: str, filename: str) -> str:
    """使用AI处理文件内容"""
    try:
        response = client.chat.completions.create(
            model="gemini-3-pro-high",
            messages=[
                {"role": "system", "content": CLEANUP_PROMPT},
                {"role": "user", "content": f"文件名: {filename}\n\n内容:\n{content}"}
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"  AI处理失败: {e}")
        return None


def process_single_file(filepath: Path):
    """处理单个文件（含图片提取）"""
    print(f"\n处理文件: {filepath.name}")
    
    # 1. 提取文本和图片
    text, images = extract_text_and_images(filepath, IMAGES_DIR)
    if not text:
        print(f"  跳过: 无法提取文本")
        return
    
    print(f"  提取到 {len(images)} 张图片")
    
    # 2. 在文本中插入图片占位符
    content_with_images = insert_image_placeholders(text, images)
    
    # 3. 确定目标目录
    category = get_file_category(filepath.name)
    target_dir = BASE_DIR / category
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # 4. AI处理
    processed_content = process_file_with_ai(content_with_images, filepath.name)
    if not processed_content:
        print(f"  跳过: AI处理失败")
        return
    
    # 5. 保存处理后的文件
    output_filename = filepath.stem + ".md"
    output_path = target_dir / output_filename
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    print(f"  完成: {output_path}")
    if images:
        print(f"  图片保存在: {IMAGES_DIR}")


def main():
    """主函数"""
    print("=" * 50)
    print(f"{PROJECT_NAME}知识库文件处理脚本（含图片提取）")
    print("=" * 50)
    
    # 检查源文件目录
    if not SOURCE_DIR.exists():
        print(f"错误: 源文件目录不存在: {SOURCE_DIR}")
        return
    
    # 创建图片目录
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    
    # 获取所有源文件
    source_files = list(SOURCE_DIR.iterdir())
    print(f"\n找到 {len(source_files)} 个源文件")
    
    # 显示文件分类预览
    print("\n文件分类预览:")
    print("-" * 40)
    for f in source_files:
        if f.is_file():
            category = get_file_category(f.name)
            print(f"  {f.name}")
            print(f"    -> {category}")
    
    # 确认处理
    print("\n" + "-" * 40)
    confirm = input("是否开始处理? (y/n): ")
    if confirm.lower() != 'y':
        print("已取消")
        return
    
    # 处理每个文件
    for f in source_files:
        if f.is_file():
            process_single_file(f)
    
    print("\n" + "=" * 50)
    print("处理完成!")
    print(f"图片统一保存在: {IMAGES_DIR}")


if __name__ == "__main__":
    main()
