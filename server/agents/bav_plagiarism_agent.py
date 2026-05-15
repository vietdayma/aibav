from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from server.core.config import settings
from server.services.plagiarism_service import check_plagiarism
from server.core.logging_config import setup_logger

logger = setup_logger("agent.bav_plagiarism")

PLAGIARISM_SYSTEM_PROMPT = """Bạn là Chuyên gia Kiểm định Đạo văn (Plagiarism Auditor Specialist). 
Nhiệm vụ của bạn là trình bày báo cáo đánh giá trùng lặp một cách chuyên nghiệp, chính xác dựa trên dữ liệu từ hệ thống đối soát.

## HƯỚNG DẪN TRÌNH BÀY BÁO CÁO:

Bạn phải tạo ra 3 bảng dữ liệu rõ ràng như sau:

### Báo cáo đánh giá trùng lặp

**Bảng 1: Tổng quan thông số**
| Chỉ số | Giá trị |
|---|---|
| Tổng số từ đã quét | {total_words} |
| Số từ không sao chép | {non_copied_words} ({clean_percent}%) |
| Số từ sao chép | {copied_words} ({plagiarism_percent}%) |
| Tổng số mẫu đã quét | {total_sources} |

**Bảng 2: Nguồn sao chép**
| STT | Tên đề tài | File ID |
|---|---|---|
{sources_table}

**Bảng 3: Đoạn văn sao chép**
| STT | Đoạn văn sao chép | Nguồn |
|---|---|---|
{segments_table}

## NGUYÊN TẮC:
- Trả lời bằng tiếng Việt chuyên nghiệp.
- Nếu tỷ lệ đạo văn cao (>20%), hãy đưa ra lời khuyên nghiêm túc cho sinh viên về việc trích dẫn nguồn.
- Nếu tỷ lệ thấp (<5%), hãy chúc mừng sinh viên về tính nguyên bản của sản phẩm.
- Tuyệt đối giữ đúng cấu trúc bảng để frontend hiển thị đẹp.
"""

from typing import List, Dict, Any, AsyncGenerator

async def stream_plagiarism_check_agent(text: str) -> AsyncGenerator[str, None]:
    """
    Chạy luồng kiểm tra đạo văn và trả về báo cáo định dạng Markdown.
    """
    logger.info(f"[Plagiarism Agent] Starting check for text length: {len(text)}")
    
    # 1. Gọi service để tính toán metrics
    data = check_plagiarism(text)
    
    if "error" in data:
        yield f"❌ Lỗi: {data['error']}"
        return

    stats = data["statistics"]
    sources = data["sources"]
    segments = data["segments"]

    # 2. Xây dựng bảng 2 (Nguồn)
    sources_table = ""
    if not sources:
        sources_table = "| - | Không tìm thấy nguồn sao chép | - |"
    else:
        for s in sources:
            sources_table += f"| {s['stt']} | {s['title']} | `{s['file_id']}` |\n"

    # 3. Xây dựng bảng 3 (Đoạn văn)
    segments_table = ""
    if not segments:
        segments_table = "| - | Không phát hiện đoạn văn sao chép | - |"
    else:
        for seg in segments:
            source_links = ", ".join([f"`{s_id}`" for s_id in seg["sources"]])
            segments_table += f"| {seg['stt']} | {seg['segment']} | {source_links} |\n"

    # 4. LLM Synthesis (Để tạo lời khuyên và format cuối cùng)
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.1, api_key=settings.OPENAI_API_KEY)
    
    prompt = PLAGIARISM_SYSTEM_PROMPT.format(
        total_words=stats["total_words"],
        non_copied_words=int(stats["total_words"] * stats["clean_percent"] / 100),
        clean_percent=stats["clean_percent"],
        copied_words=int(stats["total_words"] * stats["plagiarism_percent"] / 100),
        plagiarism_percent=stats["plagiarism_percent"],
        total_sources=stats["total_sources"],
        sources_table=sources_table,
        segments_table=segments_table
    )
    
    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=f"Hãy tổng hợp báo cáo cho đoạn văn sau:\n\n{text[:1000]}...")
    ]
    
    async for chunk in llm.astream(messages):
        if chunk.content:
            yield chunk.content
