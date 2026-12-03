"""简历文件解析：支持 PDF / Word(docx) / TXT / Markdown。"""


def extract_text(filename: str, data: bytes) -> str:
    import io

    name = (filename or "").lower()
    if name.endswith(".pdf"):
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
    elif name.endswith(".docx"):
        import docx  # python-docx

        d = docx.Document(io.BytesIO(data))
        parts = [p.text for p in d.paragraphs]
        for table in d.tables:
            for row in table.rows:
                parts.append(" ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif name.endswith((".txt", ".md")):
        text = data.decode("utf-8", errors="ignore")
    elif name.endswith(".doc"):
        raise ValueError("暂不支持老版 .doc 格式，请用 Word 另存为 .docx 或 .pdf 后再上传")
    else:
        raise ValueError("仅支持 PDF / DOCX / TXT / MD 格式的简历文件")

    text = text.strip()
    if not text:
        raise ValueError("未能从文件中提取到文字（可能是扫描版 PDF，请直接粘贴简历文本）")
    return text
