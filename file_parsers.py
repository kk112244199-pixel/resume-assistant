"""上传文件解析工具。"""

from __future__ import annotations

from io import BytesIO

class FileParseError(ValueError):
    """上传文件无法解析时抛出的异常。"""


def _decode_text_bytes(file_bytes: bytes) -> str:
    """优先按 UTF-8 解码，失败时回退到常见中文编码。"""

    for encoding in ("utf-8", "utf-8-sig", "gbk"):
        try:
            return file_bytes.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    raise FileParseError("文本文件编码无法识别，请使用 UTF-8 或 GBK 编码后重试。")


def parse_markdown_bytes(file_bytes: bytes) -> str:
    """解析 Markdown 文本。"""

    content = _decode_text_bytes(file_bytes)
    if not content:
        raise FileParseError("Markdown 文件内容为空。")
    return content


def parse_docx_bytes(file_bytes: bytes) -> str:
    """解析 Word docx 文件。"""

    from docx import Document

    document = Document(BytesIO(file_bytes))
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    content = "\n".join(paragraphs).strip()
    if not content:
        raise FileParseError("Word 文件内容为空。")
    return content


def parse_pdf_bytes(file_bytes: bytes) -> str:
    """解析 PDF 文本。"""

    # 优先尝试 pypdf；若当前环境没有安装，则自动回退到 pdfplumber。
    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(file_bytes))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        content = "\n".join(page for page in pages if page).strip()
        if content:
            return content
    except ModuleNotFoundError:
        pass

    try:
        import pdfplumber
    except ModuleNotFoundError as exc:
        raise FileParseError("当前环境缺少 PDF 解析依赖，无法解析 PDF 文件。") from exc

    with pdfplumber.open(BytesIO(file_bytes)) as pdf:
        pages = [(page.extract_text() or "").strip() for page in pdf.pages]

    content = "\n".join(page for page in pages if page).strip()
    if not content:
        raise FileParseError("PDF 文件未提取到有效文本，请确认 PDF 不是纯图片扫描件。")
    return content


def parse_uploaded_file(file_name: str, file_bytes: bytes) -> str:
    """根据文件后缀选择解析策略。"""

    lower_name = file_name.lower()

    if lower_name.endswith((".md", ".markdown")):
        return parse_markdown_bytes(file_bytes)
    if lower_name.endswith(".docx"):
        return parse_docx_bytes(file_bytes)
    if lower_name.endswith(".pdf"):
        return parse_pdf_bytes(file_bytes)

    raise FileParseError(f"暂不支持的文件类型: {file_name}")
