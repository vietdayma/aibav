"""
Tool: Tóm tắt Tài liệu
Tóm tắt nội dung tài liệu dài thành các điểm chính.
"""
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("tool.summarize")

SUMMARIZE_PROMPT = """Bạn là chuyên gia tóm tắt tài liệu nghiên cứu khoa học.

Hãy tóm tắt nội dung sau thành các điểm chính, bao gồm:
1. **Chủ đề chính**: Tài liệu nói về vấn đề gì?
2. **Phương pháp** (nếu có): Phương pháp nghiên cứu được sử dụng
3. **Kết quả chính** (nếu có): Phát hiện/kết luận quan trọng
4. **Ý nghĩa thực tiễn**: Ứng dụng trong Tài chính - Ngân hàng (nếu liên quan)

Trả lời ngắn gọn, súc tích, dùng bullet points."""


@tool
def summarize_document(text: str) -> str:
    """Tóm tắt nội dung tài liệu nghiên cứu dài thành các điểm chính.
    
    Sử dụng tool này khi:
    - Cần tóm tắt một đoạn tài liệu/paper dài
    - Cần trích xuất các điểm chính từ nội dung phức tạp
    - Sinh viên yêu cầu tóm tắt tài liệu
    
    Args:
        text: Nội dung tài liệu cần tóm tắt (có thể dài tới vài nghìn từ)
    
    Returns:
        Bản tóm tắt ngắn gọn với các điểm chính.
    """
    logger.info(f"[Summarize] Tóm tắt văn bản, length: {len(text)} chars")
    
    if len(text.strip()) < 50:
        return "Nội dung quá ngắn để tóm tắt. Hãy cung cấp tài liệu dài hơn."
    
    # Giới hạn input để tránh vượt token limit
    max_chars = 8000
    if len(text) > max_chars:
        text = text[:max_chars] + "\n\n[... nội dung bị cắt bớt do quá dài ...]"
        logger.info(f"[Summarize] Đã cắt text xuống {max_chars} chars")
    
    try:
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            max_tokens=1000,
            api_key=settings.OPENAI_API_KEY
        )
        
        messages = [
            SystemMessage(content=SUMMARIZE_PROMPT),
            HumanMessage(content=f"Tóm tắt nội dung sau:\n\n{text}")
        ]
        
        response = llm.invoke(messages)
        summary = response.content
        
        logger.info(f"[Summarize] Tóm tắt hoàn tất, output length: {len(summary)}")
        return summary
        
    except Exception as e:
        logger.error(f"[Summarize] Lỗi: {e}")
        return f"⚠️ Lỗi khi tóm tắt tài liệu: {str(e)}"
