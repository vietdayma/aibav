"""
Tool: Tìm kiếm Web (Tavily API)
Tìm kiếm thông tin học thuật trên internet khi cơ sở tri thức nội bộ không đủ.
"""
from langchain_core.tools import tool
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("tool.web_search")


@tool
def search_web(query: str, max_results: int = 5) -> str:
    """Tìm kiếm thông tin nghiên cứu khoa học trên internet.
    
    Sử dụng tool này khi:
    - Cơ sở tri thức nội bộ không có thông tin cần thiết
    - Cần tìm papers/nghiên cứu mới nhất
    - Cần thông tin bổ sung từ các nguồn bên ngoài (Google Scholar, ResearchGate, v.v.)
    
    Args:
        query: Câu truy vấn tìm kiếm (nên viết bằng tiếng Anh để kết quả tốt hơn)
        max_results: Số lượng kết quả tối đa (mặc định 5)
    
    Returns:
        Chuỗi text chứa kết quả tìm kiếm từ internet.
    """
    logger.info(f"[WebSearch] Query: '{query[:80]}...', max_results={max_results}")
    
    # Kiểm tra Tavily API key
    if not settings.TAVILY_API_KEY:
        logger.warning("[WebSearch] Chưa cấu hình TAVILY_API_KEY")
        return (
            "⚠️ Chức năng tìm kiếm web chưa được kích hoạt (chưa cấu hình TAVILY_API_KEY). "
            "Hãy trả lời dựa trên kiến thức sẵn có hoặc thông tin từ cơ sở tri thức nội bộ."
        )
    
    try:
        from tavily import TavilyClient
        
        client = TavilyClient(api_key=settings.TAVILY_API_KEY)
        
        # Phân tích query để quyết định domain
        is_research = any(kw in query.lower() for kw in ["paper", "nghiên cứu", "tạp chí", "khoa học", "journal", "bài báo"])
        
        domains = []
        if is_research:
            domains = [
                "scholar.google.com", "researchgate.net", "sciencedirect.com",
                "springer.com", "ieee.org", "arxiv.org", "jstor.org",
                "emerald.com", "wiley.com", "tapchi.hvnh.edu.vn"
            ]
        
        # Tìm kiếm với Tavily
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=max_results,
            include_domains=domains if domains else None,
        )
        
        results = response.get("results", [])
        
        if not results:
            logger.info("[WebSearch] Không tìm thấy kết quả")
            return "Không tìm thấy kết quả phù hợp trên internet cho truy vấn này."
        
        # Format kết quả
        formatted = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "Không có tiêu đề")
            url = result.get("url", "")
            content = result.get("content", "Không có nội dung")
            
            formatted.append(
                f"🌐 [{i}] {title}\n"
                f"   URL: {url}\n"
                f"   Nội dung: {content[:500]}{'...' if len(content) > 500 else ''}"
            )
        
        result_text = f"Tìm thấy {len(results)} kết quả từ internet:\n\n" + "\n\n".join(formatted)
        logger.info(f"[WebSearch] Trả về {len(results)} kết quả")
        return result_text
        
    except ImportError:
        logger.error("[WebSearch] tavily-python chưa được cài đặt")
        return "⚠️ Thư viện tìm kiếm web chưa được cài đặt. Hãy trả lời dựa trên kiến thức sẵn có."
    except Exception as e:
        logger.error(f"[WebSearch] Lỗi: {e}")
        return f"⚠️ Lỗi khi tìm kiếm web: {str(e)}"
