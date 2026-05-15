"""
Multi-Format File Parser — Trích xuất text từ các định dạng:
  PDF    → pdfplumber (text-based) + PaddleOCR fallback (scan/garbled)
  DOCX   → python-docx
  DOC    → mammoth (legacy Word)
  PPTX   → python-pptx
  HTML   → BeautifulSoup4
  TXT/MD → đọc trực tiếp

Deps bổ sung cho OCR:
  pip install paddlepaddle-gpu paddleocr pymupdf
  (CPU fallback: pip install paddlepaddle paddleocr pymupdf)

Dùng bởi:
  - /agents/regulation/documents/ingest-file (n8n gọi)
  - /agents/regulation/admin/crawl-all (deep crawl tự động)
"""
import io
import re
from pathlib import Path
from server.core.logging_config import setup_logger

logger = setup_logger("service.file_parser")


def detect_format(filename: str, content_type: str = "") -> str:
    """
    Phát hiện định dạng dựa vào extension hoặc Content-Type header.
    Returns: 'pdf' | 'docx' | 'doc' | 'pptx' | 'html' | 'txt'
    """
    ext = Path(filename.lower()).suffix.lstrip(".")
    ct = content_type.lower()
    if ext in ("pdf",) or "pdf" in ct:
        return "pdf"
    if ext in ("docx",) or "docx" in ct or "openxmlformats-officedocument.wordprocessingml" in ct:
        return "docx"
    if ext in ("doc",) or "msword" in ct:
        return "doc"
    if ext in ("pptx",) or "presentationml" in ct:
        return "pptx"
    if ext in ("ppt",):
        return "ppt"
    if ext in ("html", "htm") or "html" in ct:
        return "html"
    if ext in ("jpg", "jpeg", "png", "bmp") or "image" in ct:
        return "image"
    return "txt"


def extract_text_from_bytes(file_bytes: bytes, filename: str, content_type: str = "") -> dict:
    """
    Trích xuất text từ bytes của file, tự động nhận diện định dạng.

    Returns:
        {
            "text": str,          — full extracted text
            "pages": int,         — số trang/slide
            "format": str,        — định dạng đã nhận diện
            "char_count": int,
            "ok": bool,
            "error": str | None
        }
    """
    fmt = detect_format(filename, content_type)
    logger.info(f"[file_parser] Parsing '{filename}' as {fmt} ({len(file_bytes)} bytes)")

    extractors = {
        "pdf":  _extract_pdf,
        "docx": _extract_docx,
        "doc":  _extract_doc,
        "pptx": _extract_pptx,
        "html": _extract_html,
        "htm":  _extract_html,
        "txt":  _extract_txt,
        "image": _extract_image,
    }
    fn = extractors.get(fmt, _extract_txt)
    try:
        text, pages = fn(file_bytes)
        return {
            "text": text,
            "pages": pages,
            "format": fmt,
            "char_count": len(text),
            "ok": bool(text.strip()),
            "error": None,
        }
    except Exception as e:
        logger.error(f"[file_parser] Error parsing {filename}: {e}")
        return {"text": "", "pages": 0, "format": fmt, "char_count": 0, "ok": False, "error": str(e)}


# ──────────────────────────────────────────────────────
# Format-specific extractors
# ──────────────────────────────────────────────────────

def _is_garbled(text: str) -> bool:
    """
    Phát hiện text bị lỗi font/encoding:
    - Chứa quá nhiều ký tự replacement (?, □, �)
    - Tỷ lệ ký tự Latin/CJK/Vietnamese quá thấp so với tổng
    """
    if not text or len(text.strip()) < 30:
        return True
    # Đếm ký tự "lạ" — dấu hiệu encoding bị vỡ
    junk = sum(1 for c in text if c in ('?', '\uFFFD', '\u25A1', '\u25A0', '\u0000'))
    ratio = junk / max(len(text), 1)
    return ratio > 0.15  # > 15% ký tự lạ → coi là garbled


def _ocr_pdf_paddleocr(data: bytes) -> tuple[str, int]:
    """
    Fallback OCR cho PDF scan ảnh hoặc font bị vỡ.
    Dùng PyMuPDF để render từng trang → PaddleOCR tiếng Việt.
    GPU tự động detect: dùng CUDA nếu có
    fallback CPU nếu không có (VPS / CI-CD).
    """
    import fitz          # PyMuPDF
    import numpy as np

    logger.info("[file_parser] PDF garbled/scan detected → PaddleOCR fallback (lang=vi)")

    try:
        from paddleocr import PaddleOCR
        import paddle
        has_gpu = paddle.is_compiled_with_cuda()
        if has_gpu:
            logger.info("[file_parser] PaddleOCR: GPU mode (CUDA available ✓)")
        else:
            logger.info("[file_parser] PaddleOCR: CPU mode (no CUDA)")
    except ImportError:
        logger.warning("[file_parser] PaddleOCR chưa cài → bỏ qua OCR. Chạy: pip install paddleocr pymupdf")
        return "", 0

    ocr_engine = PaddleOCR(
        use_angle_cls=True,          # Xoay ảnh nếu bị nghiêng
        lang='vi',                    # Tiếng Việt — hỗ trợ đầy đủ dấu
        use_gpu=has_gpu,             # ⚡ GPU nếu có, CPU nếu không
        show_log=False,
        det_db_score_mode='slow',    # Chính xác hơn với text nhỏ trong quy chế
    )

    doc = fitz.open(stream=data, filetype="pdf")
    pages_text = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        # 200 DPI — đủ chất lượng cho Vietnamese OCR
        mat = fitz.Matrix(200 / 72, 200 / 72)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
        img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, 3
        )

        result = ocr_engine.ocr(img_arr, cls=True)
        if result and result[0]:
            lines = [r[1][0] for r in result[0] if r and r[1] and r[1][0].strip()]
            if lines:
                pages_text.append(f"[Trang {page_num + 1}]\n" + "\n".join(lines))

    doc.close()
    return "\n\n".join(pages_text), len(doc)



def _extract_pdf(data: bytes) -> tuple[str, int]:
    """
    PDF extraction với hỗ trợ Table thông qua pdfplumber + PaddleOCR fallback.
    """
    import pdfplumber
    
    pages_text = []
    page_count = 0
    
    try:
        # Layer 1: pdfplumber để lấy cả Text và Table cấu trúc
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            page_count = len(pdf.pages)
            for i, page in enumerate(pdf.pages):
                page_content = []
                
                # 1. Trích xuất text thuần
                text = page.extract_text()
                if text:
                    page_content.append(text.strip())
                
                # 2. Trích xuất Tables và convert sang Markdown
                tables = page.extract_tables()
                if tables:
                    for table in tables:
                        if not table or not any(table): continue
                        md_rows = []
                        for row_idx, row in enumerate(table):
                            # Clean cells: loại bỏ newline trong ô để không làm vỡ Markdown table
                            cells = [str(cell or "").strip().replace("\n", " ").replace("|", "\\|") for cell in row]
                            if not any(cells): continue
                            md_rows.append("| " + " | ".join(cells) + " |")
                            if row_idx == 0:
                                md_rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
                        
                        if md_rows:
                            page_content.append("\n\n" + "\n".join(md_rows) + "\n\n")
                
                if page_content:
                    pages_text.append(f"[Trang {i+1}]\n" + "\n\n".join(page_content))
        
        full_text = "\n\n".join(pages_text)
        
    except Exception as e:
        logger.error(f"pdfplumber extraction failed: {e}")
        full_text = ""

    # ── Layer 2: pypdf fallback if pdfplumber returns nothing ──────────────
    if not full_text.strip():
        try:
            from pypdf import PdfReader
            logger.info("[file_parser] pdfplumber empty → Trying pypdf fallback")
            reader = PdfReader(io.BytesIO(data))
            pypdf_text = []
            for page in reader.pages:
                t = page.extract_text()
                if t: pypdf_text.append(t)
            full_text = "\n\n".join(pypdf_text)
        except Exception as ex:
            logger.error(f"pypdf fallback failed: {ex}")

    # ── Layer 3: Check cần OCR không (nếu trích xuất ra rác hoặc rỗng) ────────────────
    if _is_garbled(full_text):
        logger.info(f"[file_parser] PDF text garbled or empty ({len(full_text)} chars) → PaddleOCR")
        return _ocr_pdf_paddleocr(data)

    return full_text, page_count


def _extract_docx(data: bytes) -> tuple[str, int]:
    """DOCX (Word 2007+) → python-docx với hỗ trợ Markdown Table."""
    from docx import Document
    doc = Document(io.BytesIO(data))
    
    # Duyệt qua các phần tử của document để giữ thứ tự paragraph và table
    full_elements = []
    
    # Helper để convert docx table sang markdown
    def _docx_table_to_md(table):
        rows = []
        for i, row in enumerate(table.rows):
            cells = [cell.text.strip().replace("\n", " ").replace("|", "\\|") for cell in row.cells]
            if not any(cells): continue
            rows.append("| " + " | ".join(cells) + " |")
            if i == 0: # Thêm separator sau header
                rows.append("| " + " | ".join(["---"] * len(cells)) + " |")
        return "\n\n" + "\n".join(rows) + "\n\n"

    # doc.paragraphs và doc.tables không track thứ tự lẫn nhau tốt. 
    # Dùng cách đơn giản hơn: lấy paragraph trước, sau đó nối table vào cuối 
    # (hoặc dùng _element duyệt XML nếu cần chính xác tuyệt đối, nhưng ở đây ưu tiên tính ổn định)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    
    md_tables = []
    for table in doc.tables:
        md_tables.append(_docx_table_to_md(table))
    
    text = "\n\n".join(paragraphs)
    if md_tables:
        text += "\n\n### BẢNG DỮ LIỆU TRONG FILE\n" + "\n".join(md_tables)

    sections = sum(1 for p in doc.paragraphs if p.style.name.startswith("Heading"))
    return text, max(sections, 1)



def _extract_doc(data: bytes) -> tuple[str, int]:
    """DOC (Word 97-2003) → mammoth."""
    import mammoth
    result = mammoth.extract_raw_text(io.BytesIO(data))
    text = result.value or ""
    return text, 1


def _extract_pptx(data: bytes) -> tuple[str, int]:
    """PPTX (PowerPoint) → python-pptx, lấy text từng slide."""
    from pptx import Presentation
    prs = Presentation(io.BytesIO(data))
    slides_text = []
    for i, slide in enumerate(prs.slides):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = " ".join(r.text for r in para.runs if r.text.strip())
                    if line.strip():
                        parts.append(line.strip())
        if parts:
            slides_text.append(f"[Slide {i+1}]\n" + "\n".join(parts))
    return "\n\n".join(slides_text), len(prs.slides)


def _extract_html(data: bytes) -> tuple[str, int]:
    """HTML → Dùng unified data_cleaner để giữ cấu trúc bảng và format Markdown."""
    try:
        from server.services.data_cleaner import clean_text_to_markdown_regex
        html_str = data.decode("utf-8", errors="ignore")
        text = clean_text_to_markdown_regex(html_str, doc_type="general")
        return text.strip(), 1
    except Exception as e:
        logger.error(f"HTML extraction failed: {e}")
        return data.decode("utf-8", errors="ignore"), 1


def _extract_image(data: bytes) -> tuple[str, int]:
    """
    Trích xuất text từ ảnh bằng PaddleOCR.
    """
    import numpy as np
    import cv2
    
    logger.info("[file_parser] Image file detected → PaddleOCR (lang=vi)")
    
    try:
        from paddleocr import PaddleOCR
        import paddle
        has_gpu = paddle.is_compiled_with_cuda()
    except ImportError:
        logger.warning("[file_parser] PaddleOCR not installed")
        return "", 0

    ocr_engine = PaddleOCR(
        use_angle_cls=True,
        lang='vi',
        use_gpu=has_gpu,
        show_log=False,
    )

    # Convert bytes to opencv image
    nparr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None:
        logger.error("[file_parser] Failed to decode image")
        return "", 0

    result = ocr_engine.ocr(img, cls=True)
    if result and result[0]:
        lines = [r[1][0] for r in result[0] if r and r[1] and r[1][0].strip()]
        return "\n".join(lines), 1
    
    return "", 0


def _extract_txt(data: bytes) -> tuple[str, int]:
    """TXT / Markdown — đọc trực tiếp."""
    text = data.decode("utf-8", errors="ignore")
    return text.strip(), 1
