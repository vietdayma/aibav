import logging
import re
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from server.core.config import settings

logger = logging.getLogger("service.data_cleaner")

# ── Boilerplate patterns HVNH (nâng cao) ──────────────────────────────────
_BOILERPLATE_RE = re.compile(
    r"("
    r"HocvienAliasPlainTextWebPart|HocvienMenuBarWebPart|HocvienNewsNavigatorWebPart|"
    r"HocvienViewNewsDetailWebPart|HocvienListNewsWebPart|Toggle navigation|Plain_Text_WebPart|"
    r"Dữ liệu từ danh sách tĩnh|Menu chức năng|Dữ liệu plain text|Danh sách tin tức bài viết|"
    r"Số lượt truy cập|Lượt xem|Lượt tải|Ngày \d{2}/\d{2}/\d{4}|"
    r"Phòng Đào tạo - HVNH|HỌC VIỆN NGÂN HÀNG|Banking Academy of Vietnam|"
    r"© \d{4} Banking Academy|All rights reserved|"
    r"Giới thiệu|Chức năng - Nhiệm vụ|Đội ngũ cán bộ|Tuyển sinh|Đại học Chính quy|"
    r"Chương trình Chất lượng cao|Liên thông Đại học|Các chương trình khác|"
    r"Quản lý đào tạo|Chương trình đào tạo|Kế hoạch đào tạo|Quy chế đào tạo|"
    r"Quy định của Bộ GD&ĐT|Quy định của HVNH|Tra cứu Văn bằng - Chứng chỉ|"
    r"Quy trình quản lý đào tạo|Văn bản - Biểu mẫu|Cổng thông tin sinh viên|Trao đổi sinh viên|"
    r"Nội dung \*|Gửi ý kiến|Họ và tên|Địa chỉ email|Gửi phản hồi|"
    r"Email hỗ trợ sinh viên|Điện thoại:|Fax:|Lượt xem:|Ngày \d{2}/\d{2}/\d{4}"
    r")",
    re.IGNORECASE,
)

# ── Dòng chỉ gồm số / ký tự đặc biệt — không có từ thật ──────────────────
_NOISE_LINE_RE = re.compile(r"^[\d\s\W]+$")

HTML_ENTITIES = {
    "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">",
    "&quot;": '"', "&#39;": "'", "&apos;": "'",
    "&#160;": " ", "&#8211;": "–", "&#8212;": "—", "&#8230;": "…",
}

def clean_text_to_markdown_regex(raw_text: str, doc_type: str = "general") -> str:
    """
    Pipeline làm sạch text bằng Regex tốc độ cao, chuyển đổi sang Markdown cơ bản.
    
    Args:
        raw_text: Dữ liệu văn bản thô
        doc_type: Loại tài liệu (quy_che, thong_bao, ...)
        
    Returns:
        Nội dung đã làm sạch định dạng Markdown.
    """
    if not raw_text or not raw_text.strip():
        return ""

    text = raw_text

    # Bước 1 — Decode HTML entities
    for entity, replacement in HTML_ENTITIES.items():
        text = text.replace(entity, replacement)
    text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), text)

    # Bước 2 — Xoá block script/style/nav/...
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<(?:nav|footer|header)[^>]*>.*?</(?:nav|footer|header)>", " ", text, flags=re.DOTALL | re.IGNORECASE)

    # 🎯 XỬ LÝ TABLE: Lấy cấu trúc bảng sớm để tránh bị strip mất tag cấu trúc
    def html_table_to_md(match):
        from bs4 import BeautifulSoup
        table_html = match.group(0)
        soup = BeautifulSoup(table_html, "html.parser")
        rows = soup.find_all("tr")
        if not rows: return ""
        
        md_table = []
        for i, row in enumerate(rows):
            cols = row.find_all(["td", "th"])
            col_texts = [c.get_text(strip=True).replace("\n", " ").replace("|", "\\|") for c in cols]
            if not any(col_texts): continue
            
            md_table.append("| " + " | ".join(col_texts) + " |")
            if i == 0:
                md_table.append("| " + " | ".join(["---"] * len(col_texts)) + " |")
        
        return "\n\n" + "\n".join(md_table) + "\n\n"

    # Xử lý table trước khi strip các block tags khác
    text = re.sub(r"<table[^>]*>.*?</table>", html_table_to_md, text, flags=re.DOTALL | re.IGNORECASE)

    # Bước 3 — Chuyển block-level tags thành newline, strip các tag khác
    # h1-h6 -> Markdown headers
    for i in range(1, 7):
        text = re.sub(rf"<h{i}[^>]*>(.*?)</h{i}>", rf"\n\n{'#' * i} \1\n", text, flags=re.IGNORECASE | re.DOTALL)
    
    text = re.sub(r"<(?:br|p|div|li|tr|p|div|li)[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)

    # Bước 4 — Chuẩn hóa whitespace
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Bước 5 — Lọc từng dòng
    seen_lines: set[str] = set()
    kept_lines: list[str] = []

    lines = text.splitlines()
    for line in lines:
        line = line.strip()

        # bỏ dòng quá ngắn (thường là noise/orphan words)
        if len(line) < 5:
            continue

        # bỏ boilerplate (sử dụng search để tìm thấy chuỗi rác ở bất kỳ đâu)
        # CHỈ bỏ nếu dòng KHÔNG chứa các từ khóa quan trọng của văn bản
        valuable_keywords = ["Chương", "Điều", "Khoản", "Quyết định", "Quy định", "Quy chế"]
        if doc_type == "job_description":
            valuable_keywords.extend(["Mô tả", "Yêu cầu", "Phúc lợi", "Quyền lợi", "Trách nhiệm", "Kỹ năng", "Lương", "Địa điểm"])
            

        is_valuable = any(kw.lower() in line.lower() for kw in valuable_keywords)
        if _BOILERPLATE_RE.search(line) and not is_valuable:
            continue

        # bỏ dòng chỉ chứa URL
        if re.match(r"^https?://\S+$", line):
            continue

        # bỏ dòng chỉ số/ký tự đặc biệt
        if _NOISE_LINE_RE.match(line):
            continue

        # bỏ dòng trùng
        line_key = re.sub(r"\s+", " ", line.lower())
        if line_key in seen_lines:
            continue
        seen_lines.add(line_key)
        
        # Format lại các item có vẻ là list
        if line.startswith("- ") or line.startswith("* ") or re.match(r"^\d+\.", line):
            kept_lines.append(line)
        else:
            kept_lines.append(line)

    # Gộp lại
    result = "\n\n".join(kept_lines).strip()
    return result

def clean_text_to_markdown_with_llm(raw_text: str, doc_type: str = "general") -> str:
    """
    Sử dụng LLM (Data Engineer/Analyst mode) để làm sạch dữ liệu thô.
    Lọc bỏ nhiễu, lấy chính xác nội dung cốt lõi và xuất ra định dạng Markdown chuẩn.
    
    Args:
        raw_text: Dữ liệu văn bản thô (từ PDF, HTML crawl, v.v)
        doc_type: Loại tài liệu (quy_che, thong_bao, job_description, ...)
        
    Returns:
        Nội dung đã được làm sạch dưới dạng cấu trúc Markdown.
    """
    if not raw_text or len(raw_text.strip()) < 50:
        return ""

    logger.info(f"[Data Cleaner] Đang làm sạch {len(raw_text)} ký tự. Loại: {doc_type}")
    
    try:
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.1,
            api_key=settings.OPENAI_API_KEY
        )
        
        prompt = f"""Bạn là một Data Engineer và Data Analyst xuất sắc.
Nhiệm vụ của bạn là xử lý dữ liệu cấu trúc kém (raw text từ crawl web, OCR từ PDF/ảnh) và làm sạch nó thành định dạng Markdown cô đọng, hoàn chỉnh, chỉ chứa "nội dung cốt lõi".

Loại tài liệu đang xử lý: {doc_type}

YÊU CẦU LÀM SẠCH VÀ TRÍCH XUẤT:
1. LOẠI BỎ NHIỄU: Bỏ qua toàn bộ header, footer, menu, link rác, bản quyền, quảng cáo, và những câu văn không mang thông tin trọng tâm.
2. CHẮT LỌC CỐT LÕI: Chỉ giữ lại các thông tin có giá trị cao nhất. 
    - Nếu là Quy chế/Thông báo: Giữ các điều khoản, thời gian, đối tượng, nội dung quy định.
    - Nếu là Tuyển dụng (JD): Giữ nguyên tên Cty, mức lương, yêu cầu kỹ năng, mô tả công việc.
3. FORMAT MARKDOWN CHUẨN: 
    - Dùng siêu thẻ Header (`#`, `##`, `###`) để phân chia cấu trúc logic.
    - Dùng List (`-`, `*`) cho danh sách liệt kê.
    - Làm nổi bật từ khóa quan trọng bằng in đậm (`**text**`).
4. TRUNG THỰC TUYỆT ĐỐI: KHÔNG tự bịa ra thông tin. KHÔNG giải thích lang mang. 
5. CHỈ TRẢ VỀ NỘI DUNG MARKDOWN. KHÔNG bao gồm các câu giao tiếp như "Dưới đây là nội dung...",. Viết thẳng vào nội dung Markdown luôn.

Nếu dữ liệu đầu vào quá rác và không chứa thông tin hữu ích nào về {doc_type}, hãy trả về đúng một cụm từ: "ERROR_NO_CORE_CONTENT"
"""

        # Cắt bớt nếu text quá dài để tối ưu token limit của gpt-4o-mini (khoảng 30-40k chars)
        max_chars = 35000 
        input_text = raw_text[:max_chars]

        messages = [
            SystemMessage(content=prompt),
            HumanMessage(content=f"--- DỮ LIỆU THÔ CẦN LÀM SẠCH ---\n\n{input_text}")
        ]
        
        response = llm.invoke(messages)
        clean_markdown = response.content.strip()
        
        # Strip code fences if the LLM adds them
        if clean_markdown.startswith("```markdown"):
            clean_markdown = clean_markdown[11:]
        if clean_markdown.startswith("```"):
            clean_markdown = clean_markdown[3:]
        if clean_markdown.endswith("```"):
            clean_markdown = clean_markdown[:-3]
            
        logger.info(f"[Data Cleaner] Hoàn thành. Độ dài sau làm sạch: {len(clean_markdown)} chars")
        return clean_markdown.strip()
        
    except Exception as e:
        logger.error(f"[Data Cleaner] LLM processing error: {e}")
        # Tự động fallback giữ nguyên raw_text nếu LLM lỗi để pipeline không bị gãy
        return raw_text
