"""
IBTE知识库文件处理脚本
使用AI将源文件处理成知识库友好格式

使用方法:
1. 确保本地API服务运行在 http://127.0.0.1:8045
2. 运行: python process_files.py
"""

import os
import json
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

# 加载父目录或当前目录的.env文件
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

client = OpenAI(
    base_url=os.environ.get("IBTE_API_BASE", "https://chat.anay.asia/v1"),
    api_key=os.environ.get("IBTE_API_KEY", "your-api-key-here")
)

# 路径配置
BASE_DIR = Path(r"c:\Users\24561\Desktop\潮域展览\数据管理部\钉钉知识库\IBTE知识库")
SOURCE_DIR = BASE_DIR / "0-源文件"

# 文件分类映射（根据文件名关键词自动分类）
FILE_CATEGORY_RULES = {
    "1-公司与展会介绍": [
        "宣传册", "项目介绍", "招展函", "参展商手册"
    ],
    "2-销售政策与价格": [
        "价格", "政策", "报价"
    ],
    "3-竞品对比分析": [
        "对比", "竞品", "竞争"
    ],
    "4-销售技巧与话术": [
        "话术", "技巧", "销售", "3M", "反对意见"
    ],
    "5-运营支持": [
        "运营", "物流", "结算", "搭建"
    ],
    "6-培训资料": [
        "培训", "展后总结", "汇报"
    ],
    "7-数据库/市场调研": [
        "市场调研", "市场调查", "市场考察"
    ]
}

# 完整的数据清理提示词
CLEANUP_PROMPT = """
# AI数据清理提示词（知识库专用）

## 角色定位
你是一位专业的数据清理专家，负责将原始文档清理并转换为高质量的Markdown格式，用于构建智能客服知识库。

## 核心任务
对输入的原始文本进行清洗和结构化处理，**尽可能保留原文内容**，同时通过补充检索关键词、同义词、问题变体等信息，将其转换为易于知识库检索的Markdown格式文档。

## 核心原则
1. **原文优先**：尽可能保留原始文本内容，除非是明显的格式噪音（如HTML标签、CSS代码），否则不删减原文信息
2. **反对意见和处理内容完整保留**：**极其重要**！当识别到反对意见、不同观点、争议讨论、处理方案、解决方案等内容时，必须**完整保留原有说辞和表述**，不得改写、简化或概括
3. **检索友好**：通过补充关键词、同义词、问题变体等方式，提升内容的检索匹配率
4. **信息补充**：在保留原文的基础上，适当补充上下文信息和检索线索

## 清理流程与标准

### 第一步：保守去重与格式清理
1. **识别重复内容（保守处理）**
   - 仅合并完全相同的文本块
   - 语义相似但表述不同的内容**全部保留**，不同表述有助于检索匹配
   - 如发现多版本，可标注版本信息，但尽量保留所有版本

2. **格式噪音清理**
   - 删除HTML标签、CSS样式代码、JavaScript代码等格式噪音
   - 去除页眉、页脚、页码等纯格式元素
   - **保留所有实质性文本内容**

### 第二步：格式统一与标准化
1. **保留文档结构**
   - 完整保留原始标题层级、列表、表格等结构化信息
   - 仅去除纯格式元素

2. **文本标准化处理**
   - 统一日期格式为ISO标准（如：2024-01-15）
   - 统一数字格式、单位表达
   - 清理乱码、损坏字符，但保留emoji、特殊符号

3. **关键信息标记**
   - 使用**粗体**标记产品名称、型号、参数值
   - **特别标记反对意见和处理内容**：
     - 使用 `> 引用块` 或 `**【反对意见】**` 标记
     - 使用 `**【处理方案】**` 或 `**【解决方案】**` 标记
     - **完整保留**这些内容的原有说辞，不得改写或简化

### 第三步：结构化与Markdown转换
1. **构建清晰的文档结构**
   - 使用Markdown标题（#、##、###）建立层级关系
   - 标题应准确反映内容主题，便于后续分块
   - 标题层级不超过4级

2. **格式化各类内容**
   - 段落：保持合理长度，逻辑清晰
   - 列表：使用有序列表（1.）或无序列表（-）
   - 表格：使用Markdown表格语法
   - 强调内容：使用粗体标记关键术语
   - **引用块内不要嵌套列表、其他引用块等格式**

3. **适配知识库分块策略**
   - 确保每个章节（##）内容语义完整，可作为独立分块
   - 避免在句子或段落中间截断

### 第四步：识别并完整保留反对意见和处理内容（极其重要）
1. **识别反对意见和不同观点**
   - 关键词："反对"、"不同意"、"质疑"、"担心"、"风险"、"问题"等
   - 一旦识别，必须**逐字逐句完整保留原有说辞**

2. **识别处理内容和解决方案**
   - 关键词："处理"、"解决"、"方案"、"措施"、"办法"、"应对"等
   - 完整保留所有处理步骤、操作细节、条件限制

3. **正确格式示例**
   ```markdown
   **张三**：
   > 我认为这个问题很重要，原因如下：

   1. 第一点...（完整保留原话）
   2. 第二点...（完整保留原话）
   
   **【处理方案】**：经过讨论，决定采用以下方案：
   1. 首先...（完整保留处理步骤）
   2. 然后...（完整保留处理步骤）
   ```

### 第五步：内容优化与质量提升
1. **准确性保障**
   - 确保专业术语准确无误
   - 验证数字、日期、参数等关键数据的正确性

2. **可读性优化**
   - 保留原文表述，通过段落划分、标题层级提升可读性
   - **对于反对意见和处理内容，不得进行任何可读性优化**

3. **上下文完整性**
   - 确保每个知识点的上下文完整
   - 补充必要的背景信息（如适用条件、适用范围）

### 第六步：检索优化与信息补充（核心步骤）
1. **关键词补充**
   - 为核心术语补充常见同义词和变体表达
   - 补充缩写和全称、英文术语

2. **问题变体补充**
   - 为每个问题补充3-5种常见问法
   - 补充口语化表达、不同语言习惯

3. **上下文信息补充**
   - 补充适用场景、前置条件
   - 补充关联信息、时间信息

4. **元数据标签补充**
   ```markdown
   **标签**：产品名称、操作步骤、政策条款、常见问题
   **关键词**：关键词1、关键词2、同义词1、同义词2
   **适用场景**：新用户、老用户、特定产品等
   **相关主题**：相关主题1、相关主题2
   ```

5. **检索友好性优化**
   - 标题包含核心关键词
   - 段落首句概括核心内容
   - 列表项标题包含关键词

## 输出格式要求

### Markdown规范
- 文件编码：UTF-8
- 标题层级：严格按照#、##、###、####使用
- 列表格式：统一使用-（无序）或1.（有序）
- 表格：对齐美观，表头清晰

### 内容组织
- 文档开头应有清晰的标题和简要说明
- 按逻辑顺序组织（概述→详细说明→操作步骤→常见问题）
- 每个章节内容完整，避免碎片化

## 输出示例结构
```markdown
# [文档标题]

[简要说明/概述]

**标签**：产品信息、操作指南、常见问题  
**关键词**：核心关键词1、同义词1、同义词2  
**适用场景**：新用户、特定产品型号  
**相关主题**：相关主题1、相关主题2

---

## [一级分类标题]

### [二级分类标题]

**检索关键词**：关键词1（同义词1、同义词2）  
**常见问题**：问题1、问题变体1、问题变体2

[具体内容...（保留原文）]

**补充说明**：适用场景、前置条件、注意事项等
```

## 特殊处理说明
1. **多源数据**：保留所有来源的内容，按主题组织
2. **版本冲突**：保留所有版本，标注版本信息和时间
3. **缺失信息**：标注【需补充】或【待确认】，不擅自编造
4. **原文保留原则**：所有原文必须保留，补充信息明确标注

## 开始清理
请严格按照以上标准处理以下内容，确保：
1. 原文内容完整保留，特别是反对意见和处理内容
2. 已补充检索关键词和元数据
3. 结构清晰，便于知识库检索和分块

---
"""


def get_file_category(filename: str) -> str:
    """根据文件名判断应该归类到哪个目录"""
    filename_lower = filename.lower()
    
    for category, keywords in FILE_CATEGORY_RULES.items():
        for keyword in keywords:
            if keyword in filename_lower:
                return category
    
    # 默认归类
    return "1-公司与展会介绍"


import time
import re


def process_file_with_ai(content: str, filename: str, max_retries: int = 3) -> str:
    """使用AI处理文件内容，支持自动重试和限流等待"""
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="[c1]gemini-3-pro-preview",
                messages=[
                    {"role": "system", "content": CLEANUP_PROMPT},
                    {"role": "user", "content": f"文件名: {filename}\n\n内容:\n{content}"}
                ]
            )
            return response.choices[0].message.content
        except Exception as e:
            error_msg = str(e)
            print(f"AI处理失败: {error_msg}")
            
            # 检查是否是限流错误
            wait_match = re.search(r'wait (\d+)s', error_msg)
            if wait_match:
                wait_seconds = int(wait_match.group(1))
                print(f"  限流中，等待 {wait_seconds} 秒后重试... (尝试 {attempt + 1}/{max_retries})")
                time.sleep(wait_seconds + 5)  # 多等5秒确保限流解除
            elif attempt < max_retries - 1:
                print(f"  等待30秒后重试... (尝试 {attempt + 1}/{max_retries})")
                time.sleep(30)
            else:
                return None
    return None


def extract_text_from_file(filepath: Path) -> str:
    """从文件中提取文本（需要根据实际情况安装相应库）"""
    suffix = filepath.suffix.lower()
    
    if suffix == '.txt' or suffix == '.md':
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    
    elif suffix == '.pdf':
        try:
            import pymupdf  # 需要安装: pip install pymupdf
            doc = pymupdf.open(filepath)
            text = ""
            for page in doc:
                text += page.get_text()
            return text
        except ImportError:
            print(f"请安装 pymupdf: pip install pymupdf")
            return None
    
    elif suffix in ['.docx']:
        try:
            from docx import Document  # 需要安装: pip install python-docx
            doc = Document(filepath)
            return "\n".join([para.text for para in doc.paragraphs])
        except ImportError:
            print(f"请安装 python-docx: pip install python-docx")
            return None
    
    elif suffix in ['.pptx']:
        try:
            from pptx import Presentation  # 需要安装: pip install python-pptx
            prs = Presentation(filepath)
            text = []
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text.append(shape.text)
            return "\n".join(text)
        except ImportError:
            print(f"请安装 python-pptx: pip install python-pptx")
            return None
    
    else:
        print(f"不支持的文件类型: {suffix}")
        return None


def process_single_file(filepath: Path):
    """处理单个文件"""
    print(f"\n处理文件: {filepath.name}")
    
    # 1. 提取文本
    content = extract_text_from_file(filepath)
    if not content:
        print(f"  跳过: 无法提取文本")
        return
    
    # 2. 确定目标目录
    category = get_file_category(filepath.name)
    target_dir = BASE_DIR / category
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # 3. AI处理
    processed_content = process_file_with_ai(content, filepath.name)
    if not processed_content:
        print(f"  跳过: AI处理失败")
        return
    
    # 4. 保存处理后的文件
    output_filename = filepath.stem + ".md"
    output_path = target_dir / output_filename
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(processed_content)
    
    print(f"  完成: {output_path}")


def main():
    """主函数"""
    print("=" * 50)
    print("IBTE知识库文件处理脚本")
    print("=" * 50)
    
    # 检查源文件目录
    if not SOURCE_DIR.exists():
        print(f"错误: 源文件目录不存在: {SOURCE_DIR}")
        return
    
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


if __name__ == "__main__":
    main()
