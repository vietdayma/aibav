"""
BAV LLM Router Agent — Phân luồng query đến đúng agent.

Thiết kế:
  - INPUT: query + (optional) student_major_code + chat_history
  - OUTPUT: {agent, major_code, confidence, refined_query}
  - KHÔNG gọi web search, KHÔNG trả lời trực tiếp
  - Dùng gpt-4o-mini với structured output (JSON mode) → ultra-fast routing
  - Target: < 1 giây để phân luồng

Routes:
  "job"         → Job Agent (tìm việc, CV evaluation, HR email)
  "regulation"  → Regulation Agent (quy chế, học bổng, sự kiện, hành chính)
  "major"       → Major Advisor Agent (tư vấn ngành học, tuyển sinh)
  "research"    → Research Agent (nghiên cứu khoa học)
  "general"     → Trả lời trực tiếp (câu hỏi đơn giản)
"""
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("agent.bav_router")

ROUTER_SYSTEM_PROMPT = """Bạn là hệ thống phân luồng thông minh cho một multi-agent hỗ trợ sinh viên Học viện Ngân hàng (HVNH).

## Nhiệm vụ
Phân tích câu hỏi và quyết định agent nào phù hợp nhất để xử lý.

## Các Agent có sẵn:
- **job**: Tìm việc làm, đánh giá CV, gửi CV cho HR, tư vấn nghề nghiệp
- **regulation**: Quy chế học tập, học bổng, sự kiện, thủ tục hành chính, điểm rèn luyện, đăng ký học
- **major**: Tư vấn ngành học, so sánh ngành, điểm chuẩn tuyển sinh, lộ trình học tập, định hướng sau tốt nghiệp
- **research**: Nghiên cứu khoa học, học thuật, bài báo, đề tài nghiên cứu
- **general**: Hỏi thăm, câu hỏi chung, không thuộc nhóm nào trên

## Trả về JSON (chỉ JSON, không thêm gì khác):
{
  "agent": "<job|regulation|major|research|general>",
  "major_code": "<mã ngành nếu có, ví dụ 'FIN02' hoặc null>",
  "confidence": <0.0 đến 1.0>,
  "refined_query": "<câu hỏi được viết lại súc tích, loại thông tin thừa>",
  "reason": "<lý do ngắn gọn tại sao chọn agent này>"
}

## Ví dụ:
Query: "tôi học ngành ngân hàng muốn tìm việc làm thực tập"
→ {"agent": "job", "major_code": "BANK02", "confidence": 0.95, "refined_query": "tìm việc làm thực tập ngành ngân hàng", "reason": "Yêu cầu tìm việc có mention ngành ngân hàng"}

Query: "điểm chuẩn ngành tài chính năm nay là bao nhiêu?"
→ {"agent": "major", "major_code": "FIN02", "confidence": 0.9, "refined_query": "điểm chuẩn ngành tài chính 2024", "reason": "Hỏi về điểm chuẩn tuyển sinh"}

Query: "làm sao để xin bảo lưu học tập?"
→ {"agent": "regulation", "major_code": null, "confidence": 0.98, "refined_query": "thủ tục xin bảo lưu học tập HVNH", "reason": "Thủ tục hành chính học vụ"}
"""


async def route_query(
    query: str,
    major_code: str = None,
    chat_history: list = None,
) -> dict:
    """
    Dùng LLM nhỏ (gpt-4o-mini) để phân luồng query đến đúng agent.
    Target latency: < 1 giây (low token, JSON mode).
    
    Returns:
        {
          "agent": str,
          "major_code": str | None,
          "confidence": float,
          "refined_query": str,
          "reason": str
        }
    """
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0,
        max_tokens=150,          # Giới hạn chặt → nhanh hơn
        api_key=settings.OPENAI_API_KEY,
        model_kwargs={"response_format": {"type": "json_object"}},
    )
    
    context_parts = []
    if major_code:
        from server.data.hvnh_majors import get_major_by_code
        major = get_major_by_code(major_code)
        if major:
            context_parts.append(f"Sinh viên thuộc ngành: {major.get('name')} ({major_code})")
    
    if chat_history:
        recent = chat_history[-2:]
        for msg in recent:
            role = msg.get("role", "")
            content = msg.get("content", "")[:100]
            context_parts.append(f"[{role}]: {content}")
    
    user_content = query
    if context_parts:
        user_content = "\n".join(context_parts) + f"\n\nCâu hỏi hiện tại: {query}"
    
    try:
        resp = await llm.ainvoke([
            SystemMessage(content=ROUTER_SYSTEM_PROMPT),
            HumanMessage(content=user_content)
        ])
        
        result = json.loads(resp.content)
        logger.info(f"[Router] '{query[:50]}' → agent={result.get('agent')} confidence={result.get('confidence')}")
        return result
    
    except Exception as e:
        logger.error(f"[Router] Failed: {e}, defaulting to regulation")
        return {
            "agent": "regulation",
            "major_code": major_code,
            "confidence": 0.5,
            "refined_query": query,
            "reason": "Router fallback"
        }
