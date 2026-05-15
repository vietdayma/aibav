"""
Tools nâng cao cho Research Agent:
- summarize_url_tool: Tóm tắt nội dung trang web/paper từ URL
- create_outline_tool: Tạo đề cương nghiên cứu từ chủ đề
- compare_papers_tool: So sánh 2 tài liệu/paper
"""
import httpx
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("tool.research_tools")

# ======================================================
# TOOL 1: Tóm tắt nội dung URL
# ======================================================

@tool
def summarize_url_tool(url: str) -> str:
    """Tóm tắt nội dung của một trang web hoặc bài báo khoa học từ URL.
    
    Sử dụng tool này khi:
    - User cung cấp một URL và muốn hiểu nội dung chính
    - Cần tóm tắt một paper/bài báo từ link
    - Cần đọc nhanh nội dung một trang web nghiên cứu
    
    Args:
        url: Đường dẫn URL của trang web hoặc paper cần tóm tắt
        
    Returns:
        Bản tóm tắt ngắn gọn gồm: chủ đề, phương pháp, kết quả chính, ý nghĩa.
    """
    logger.info(f"[summarize_url] Đang đọc URL: {url}")
    
    # Bước 1: Fetch nội dung trang web
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        with httpx.Client(timeout=15.0, follow_redirects=True) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()
            html_content = response.text
    except httpx.TimeoutException:
        return f"⚠️ Timeout khi đọc URL: {url}. Trang có thể quá chậm hoặc bị chặn."
    except httpx.HTTPStatusError as e:
        return f"⚠️ Lỗi HTTP {e.response.status_code} khi truy cập URL: {url}"
    except Exception as e:
        return f"⚠️ Không thể truy cập URL: {url}. Lỗi: {str(e)}"
    
    # Bước 2: Trích xuất text từ HTML (đơn giản)
    try:
        from html.parser import HTMLParser
        
        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.texts = []
                self.skip_tags = {'script', 'style', 'nav', 'footer', 'header'}
                self.current_skip = False
                
            def handle_starttag(self, tag, attrs):
                if tag in self.skip_tags:
                    self.current_skip = True
                    
            def handle_endtag(self, tag):
                if tag in self.skip_tags:
                    self.current_skip = False
                    
            def handle_data(self, data):
                if not self.current_skip:
                    text = data.strip()
                    if len(text) > 20:
                        self.texts.append(text)
        
        parser = TextExtractor()
        parser.feed(html_content)
        raw_text = "\n".join(parser.texts)
        
        # Giới hạn 6000 chars để tránh vượt token
        if len(raw_text) > 6000:
            raw_text = raw_text[:6000] + "\n\n[... nội dung bị cắt bớt ...]"
            
        if len(raw_text.strip()) < 100:
            return f"⚠️ Không thể trích xuất đủ nội dung từ {url}. Trang có thể yêu cầu đăng nhập hoặc dùng JavaScript."
            
    except Exception as e:
        return f"⚠️ Lỗi khi parse nội dung HTML: {str(e)}"
    
    # Bước 3: Tóm tắt bằng LLM
    try:
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            max_tokens=800,
            api_key=settings.OPENAI_API_KEY
        )
        
        prompt = f"""Bạn là chuyên gia tóm tắt tài liệu học thuật. Hãy tóm tắt nội dung sau từ URL: {url}

Trình bày theo cấu trúc:
📌 **Chủ đề chính**: [1-2 câu]
📊 **Phương pháp** (nếu có): [phương pháp nghiên cứu]
🎯 **Kết quả/Nội dung chính**: [3-5 bullet points quan trọng nhất]
💡 **Ý nghĩa thực tiễn**: [liên hệ Tài chính - Ngân hàng nếu có]

Nội dung trang web:
{raw_text}"""
        
        response = llm.invoke([HumanMessage(content=prompt)])
        logger.info(f"[summarize_url] Tóm tắt thành công, {len(response.content)} chars")
        return f"📰 **Tóm tắt từ:** {url}\n\n{response.content}"
        
    except Exception as e:
        logger.error(f"[summarize_url] Lỗi LLM: {e}")
        return f"⚠️ Lỗi khi tóm tắt: {str(e)}"


# ======================================================
# TOOL 2: Tạo đề cương nghiên cứu
# ======================================================

@tool
def create_outline_tool(topic: str, major: str = "Tài chính - Ngân hàng") -> str:
    """Tạo đề cương nghiên cứu khoa học chi tiết từ một chủ đề cho sinh viên HVNH.
    
    Sử dụng tool này khi:
    - User muốn viết bài báo/khóa luận và cần gợi ý cấu trúc
    - User hỏi về cách triển khai một chủ đề nghiên cứu
    - Cần tạo outline đề tài khoa học
    
    Args:
        topic: Chủ đề nghiên cứu (ví dụ: "Tác động của AI đến ngành ngân hàng")
        major: Ngành học (mặc định: "Tài chính - Ngân hàng")
        
    Returns:
        Đề cương nghiên cứu đầy đủ gồm tiêu đề, mục tiêu, câu hỏi, phương pháp, cấu trúc.
    """
    logger.info(f"[create_outline] Tạo đề cương: '{topic}' - Ngành: {major}")
    
    try:
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.6,
            max_tokens=1500,
            api_key=settings.OPENAI_API_KEY
        )
        
        system = """Bạn là chuyên gia hướng dẫn nghiên cứu khoa học tại Học viện Ngân hàng (HVNH).
Nhiệm vụ: Tạo đề cương nghiên cứu khoa học chuẩn học thuật, phù hợp với sinh viên đại học."""

        prompt = f"""Tạo đề cương nghiên cứu khoa học hoàn chỉnh cho chủ đề sau:

**Chủ đề:** {topic}
**Ngành học:** {major}

Cung cấp theo cấu trúc sau:

---
## 📑 ĐỀ CƯƠNG NGHIÊN CỨU KHOA HỌC

### 1. Tiêu đề đề tài (3 gợi ý tiêu đề)
- Tiêu đề 1: ...
- Tiêu đề 2: ...
- Tiêu đề 3: ...

### 2. Tính cấp thiết / Lý do chọn đề tài
[3-4 câu về tầm quan trọng]

### 3. Mục tiêu nghiên cứu
- Mục tiêu tổng quát: ...
- Mục tiêu cụ thể: (3-4 điểm)

### 4. Câu hỏi nghiên cứu
1. ...
2. ...
3. ...

### 5. Phạm vi & Đối tượng nghiên cứu
- Đối tượng nghiên cứu: ...
- Phạm vi không gian: ...
- Phạm vi thời gian: ...

### 6. Phương pháp nghiên cứu
- Phương pháp chính: ...
- Phương pháp thu thập dữ liệu: ...
- Phương pháp phân tích: ...

### 7. Cấu trúc bài nghiên cứu (5 chương)
- Chương 1: Tổng quan lý luận
- Chương 2: ...
- Chương 3: ...
- Chương 4: ...
- Chương 5: Kết luận và kiến nghị

### 8. Tài liệu tham khảo gợi ý (5-8 nguồn)
---"""
        
        response = llm.invoke([
            SystemMessage(content=system),
            HumanMessage(content=prompt)
        ])
        
        logger.info(f"[create_outline] Tạo đề cương thành công")
        return response.content
        
    except Exception as e:
        logger.error(f"[create_outline] Lỗi: {e}")
        return f"⚠️ Lỗi khi tạo đề cương: {str(e)}"


# ======================================================
# TOOL 3: So sánh 2 papers/tài liệu
# ======================================================

@tool
def compare_papers_tool(paper1: str, paper2: str) -> str:
    """So sánh chi tiết 2 bài báo/tài liệu nghiên cứu theo nhiều tiêu chí học thuật.
    
    Sử dụng tool này khi:
    - User muốn so sánh 2 papers về cùng một chủ đề
    - Cần phân tích điểm giống/khác giữa 2 nghiên cứu
    - User cung cấp 2 abstract/nội dung paper để đối chiếu
    
    Args:
        paper1: Nội dung/abstract của tài liệu thứ nhất (hoặc URL)
        paper2: Nội dung/abstract của tài liệu thứ hai (hoặc URL)
        
    Returns:
        Bảng so sánh chi tiết theo phương pháp, kết quả, hạn chế, đóng góp.
    """
    logger.info(f"[compare_papers] So sánh 2 tài liệu")
    
    if len(paper1.strip()) < 30 or len(paper2.strip()) < 30:
        return "⚠️ Vui lòng cung cấp đủ nội dung cho cả 2 tài liệu (ít nhất 30 ký tự mỗi bài)."
    
    # Giới hạn độ dài
    max_len = 3000
    if len(paper1) > max_len:
        paper1 = paper1[:max_len] + "...[cắt bớt]"
    if len(paper2) > max_len:
        paper2 = paper2[:max_len] + "...[cắt bớt]"
    
    try:
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            max_tokens=1200,
            api_key=settings.OPENAI_API_KEY
        )
        
        prompt = f"""So sánh chi tiết 2 tài liệu nghiên cứu sau theo góc nhìn học thuật:

**TÀI LIỆU 1:**
{paper1}

---

**TÀI LIỆU 2:**
{paper2}

---

Hãy phân tích theo bảng so sánh:

## 📊 BẢNG SO SÁNH 2 TÀI LIỆU

| Tiêu chí | Tài liệu 1 | Tài liệu 2 |
|----------|------------|------------|
| Chủ đề chính | | |
| Phương pháp nghiên cứu | | |
| Đối tượng nghiên cứu | | |
| Kết quả chính | | |
| Hạn chế | | |
| Đóng góp mới | | |

## 🔍 Phân tích chi tiết

### Điểm tương đồng:
- ...

### Điểm khác biệt chính:
- ...

### Tài liệu nào phù hợp hơn cho nghiên cứu về [chủ đề chung]:
[Nhận xét và lý do]"""
        
        response = llm.invoke([HumanMessage(content=prompt)])
        logger.info(f"[compare_papers] So sánh thành công")
        return response.content
        
    except Exception as e:
        logger.error(f"[compare_papers] Lỗi: {e}")
        return f"⚠️ Lỗi khi so sánh tài liệu: {str(e)}"
