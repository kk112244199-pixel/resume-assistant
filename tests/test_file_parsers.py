from __future__ import annotations

from io import BytesIO

import pytest
from docx import Document

from file_parsers import FileParseError, parse_docx_bytes, parse_markdown_bytes, parse_uploaded_file


def test_parse_markdown_bytes_returns_text() -> None:
    content = parse_markdown_bytes("# 标题\n\n这是 JD 内容。".encode("utf-8"))

    assert "这是 JD 内容" in content


def test_parse_docx_bytes_returns_text() -> None:
    document = Document()
    document.add_paragraph("这是简历内容")
    buffer = BytesIO()
    document.save(buffer)

    content = parse_docx_bytes(buffer.getvalue())

    assert "这是简历内容" in content


def test_parse_uploaded_file_rejects_unknown_extension() -> None:
    with pytest.raises(FileParseError) as exc_info:
        parse_uploaded_file("resume.txt", b"plain text")

    assert "暂不支持" in str(exc_info.value)
