"""
Tool: Tìm kiếm Cơ sở Tri thức (ChromaDB)
Tìm kiếm tài liệu nghiên cứu trong ChromaDB vector database.
"""
import chromadb
from langchain_core.tools import tool
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("tool.search_knowledge")

# Collection mặc định cho agent nghiên cứu
DEFAULT_COLLECTION = settings.COLLECTION_RESEARCH


def _get_chroma_client():
    """Kết nối ChromaDB."""
    try:
        client = chromadb.HttpClient(
            host=settings.CHROMA_DB_HOST,
            port=settings.CHROMA_DB_PORT
        )
        return client
    except Exception as e:
        logger.error(f"Lỗi kết nối ChromaDB: {e}")
        return None


@tool
def search_knowledge_base(
    query: str,
    n_results: int = 5,
    collection_name: str = DEFAULT_COLLECTION,
) -> str:
    """Tìm kiếm tài liệu nghiên cứu khoa học trong cơ sở tri thức HVNH (ChromaDB).
    
    Sử dụng tool này khi cần tìm papers, tài liệu học thuật, nghiên cứu khoa học
    đã được lưu trong hệ thống. Kết quả trả về bao gồm nội dung tài liệu và metadata.
    
    Args:
        query: Câu truy vấn tìm kiếm (ví dụ: "phương pháp nghiên cứu định lượng trong tài chính")
        n_results: Số lượng kết quả tối đa (mặc định 5)
        collection_name: Tên collection trong ChromaDB (mặc định "nghien_cuu_khoa_hoc")
    
    Returns:
        Chuỗi text chứa các tài liệu tìm được kèm metadata, hoặc thông báo không tìm thấy.
    """
    logger.info(f"[SearchKB] Query: '{query[:80]}...', collection: {collection_name}, n={n_results}")
    
    try:
        client = _get_chroma_client()
        if not client:
            return "⚠️ Không kết nối được cơ sở tri thức. Hãy thử hỏi lại hoặc sử dụng tìm kiếm web."
        
        # Lấy hoặc tạo collection
        try:
            collection = client.get_or_create_collection(
                name=collection_name,
                metadata={"description": f"Knowledge base: {collection_name}"}
            )
        except Exception as e:
            logger.error(f"[SearchKB] Lỗi collection '{collection_name}': {e}")
            return f"⚠️ Không tìm thấy collection '{collection_name}' trong cơ sở tri thức."
        
        doc_count = collection.count()
        if doc_count == 0:
            logger.info(f"[SearchKB] Collection '{collection_name}' trống")
            return (
                f"Cơ sở tri thức '{collection_name}' hiện chưa có tài liệu. "
                "Có thể sử dụng tìm kiếm web để tìm thông tin thay thế."
            )
        
        # Truy vấn ChromaDB
        safe_n = min(n_results, doc_count)
        results = collection.query(
            query_texts=[query],
            n_results=safe_n,
            include=["documents", "metadatas", "distances"]
        )
        
        if not results or not results.get("documents") or not results["documents"][0]:
            return "Không tìm thấy tài liệu liên quan trong cơ sở tri thức."
        
        # Format kết quả
        docs = results["documents"][0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        
        formatted_results = []
        for i, (doc, meta, dist) in enumerate(zip(docs, metadatas, distances), 1):
            # Build metadata string
            meta_parts = []
            if meta:
                if meta.get("tieu_de") or meta.get("title"):
                    meta_parts.append(f"Tiêu đề: {meta.get('tieu_de') or meta.get('title')}")
                if meta.get("tac_gia") or meta.get("author"):
                    meta_parts.append(f"Tác giả: {meta.get('tac_gia') or meta.get('author')}")
                if meta.get("nguon") or meta.get("source"):
                    val = meta.get("nguon") or meta.get("source")
                    if str(val).startswith("http"):
                        meta_parts.append(f"URL: {val}")
                    else:
                        meta_parts.append(f"Nguồn: {val}")
                if meta.get("url"):
                    meta_parts.append(f"URL: {meta.get('url')}")
                if meta.get("nam") or meta.get("year"):
                    meta_parts.append(f"Năm: {meta.get('nam') or meta.get('year')}")
            
            meta_str = " | ".join(meta_parts) if meta_parts else "Không có metadata"
            relevance = round((1 - dist) * 100, 1) if dist < 1 else round(dist, 3)
            
            formatted_results.append(
                f"📄 [{i}] {meta_str}\n"
                f"   Độ liên quan: {relevance}%\n"
                f"   Nội dung: {doc[:600]}{'...' if len(doc) > 600 else ''}"
            )
        
        result_text = f"Tìm thấy {len(docs)} tài liệu liên quan:\n\n" + "\n\n".join(formatted_results)
        logger.info(f"[SearchKB] Trả về {len(docs)} kết quả")
        return result_text
        
    except Exception as e:
        logger.error(f"[SearchKB] Lỗi: {e}")
        return f"⚠️ Lỗi khi tìm kiếm cơ sở tri thức: {str(e)}"
