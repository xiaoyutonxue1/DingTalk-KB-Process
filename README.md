# 潮域展览钉钉知识库自动化处理工具

该项目用于自动处理潮域展览（CHWE, IGHE, IBTE）等项目的源文件，利用 AI（Gemini/Claude）将 Docx、PDF、PPTX 等格式的原始资料清洗、脱敏并转换为适用于钉钉知识库的 Markdown 格式。

## 项目结构

```
钉钉知识库/
├── .env                # API 密钥配置文件（不上传至 GitHub）
├── .gitignore          # 忽略源文件和敏感数据
├── CHWE知识库/         # 出海网跨境电商展知识库
│   ├── 0-源文件/       # 原始文档存放处
│   ├── process_files.py # 处理脚本
│   └── ...             # 分类文件夹
├── IGHE知识库/         # 国际家居用品展知识库
│   ├── 0-源文件/
│   └── process_files.py
└── IBTE知识库/         # 国际婴童用品展知识库
    ├── 0-源文件/
    └── process_files.py
```

## 核心功能

1. **自动提取文本**：支持 PDF、Docx、PPTX 及纯文本格式。
2. **AI 数据清洗**：使用 AI 自动识别文档结构，保留核心业务逻辑和反对意见处理方案。
3. **自动分类**：基于文件关键词自动将处理后的 Markdown 移动到对应的业务分类文件夹（如：销售政策、运营支持等）。
4. **检索优化**：AI 会自动补充同义词、问题变体和元数据标签，提升知识库检索率。

## 安装与使用

### 1. 环境准备
确保已安装 Python 3.8+，并安装依赖：
```bash
pip install openai pymupdf python-docx python-pptx python-dotenv
```

### 2. 配置 API Key
在项目根目录创建 `.env` 文件，格式如下：
```env
CHWE_API_BASE=你的API地址
CHWE_API_KEY=你的API密钥

IBTE_API_BASE=你的API地址
IBTE_API_KEY=你的API密钥
```

### 3. 开始处理
将源文件放入对应项目的 `0-源文件` 目录，然后运行脚本：
```bash
cd CHWE知识库
python process_files.py
```

## 开发与维护
该项目遵循 SOLID 设计模式，易于扩展到新的展会项目。

---
© 2026 潮域展览 数据管理部
