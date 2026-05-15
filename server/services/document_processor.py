"""
Document Processor Service
Xử lý tài liệu thô từ n8n: chunking → embedding → lưu vào ChromaDB.

Pipeline:
    n8n crawl raw text → API endpoint → process_document() → ChromaDB
"""
import uuid
import chromadb
from datetime import datetime
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("service.document_processor")

# =====================================================
# CHUNKING CONFIG
# =====================================================
DEFAULT_CHUNK_SIZE = 500
DEFAULT_CHUNK_OVERLAP = 100

# =====================================================
# CHROMA CLIENT
# =====================================================
_chroma_client = None


def get_chroma_client():
    """Lấy ChromaDB client (singleton)."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.HttpClient(
            host=settings.CHROMA_DB_HOST,
            port=settings.CHROMA_DB_PORT
        )
        logger.info(f"Kết nối ChromaDB: {settings.CHROMA_DB_HOST}:{settings.CHROMA_DB_PORT}")
    return _chroma_client


def get_embeddings():
    """Tạo OpenAI Embeddings instance."""
    return OpenAIEmbeddings(
        model="text-embedding-3-small",
        api_key=settings.OPENAI_API_KEY
    )


# =====================================================
# CORE PROCESSING
# =====================================================
def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """
    Chia văn bản thành các chunks nhỏ.
    
    Args:
        text: Văn bản gốc
        chunk_size: Kích thước mỗi chunk (số ký tự)
        chunk_overlap: Độ chồng lấp giữa các chunks
    
    Returns:
        Danh sách các chunks
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", ", ", " ", ""],
        length_function=len,
    )
    
    chunks = splitter.split_text(text)
    logger.info(f"Chia text ({len(text)} chars) → {len(chunks)} chunks (size={chunk_size}, overlap={chunk_overlap})")
    return chunks


async def process_document(
    content: str,
    metadata: dict = None,
    collection_name: str = "nghien_cuu_khoa_hoc",
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> dict:
    """
    Xử lý tài liệu: chunk → embed → lưu vào ChromaDB.
    
    Args:
        content: Nội dung tài liệu (text thô từ n8n)
        metadata: Metadata bổ sung {title, author, source_url, tags, ...}
        collection_name: Tên collection trong ChromaDB
        chunk_size: Kích thước chunk
        chunk_overlap: Độ chồng lấp
    
    Returns:
        dict: {
            "status": "success",
            "collection": "nghien_cuu_khoa_hoc",
            "total_chunks": 12,
            "document_id": "uuid",
        }
    """
    if not content or len(content.strip()) < 10:
        return {"status": "error", "message": "Nội dung tài liệu quá ngắn hoặc trống"}
    
    metadata = metadata or {}
    doc_id = str(uuid.uuid4())
    
    logger.info(
        f"[Process] Bắt đầu xử lý tài liệu | "
        f"Title: {metadata.get('title', 'N/A')[:50]} | "
        f"Length: {len(content)} chars | "
        f"Collection: {collection_name}"
    )
    
    try:
        # 1. Chunking
        chunks = chunk_text(content, chunk_size, chunk_overlap)
        
        if not chunks:
            return {"status": "error", "message": "Không thể chia tài liệu thành chunks"}
        
        # 2. Embedding
        embeddings = get_embeddings()
        logger.info(f"[Process] Embedding {len(chunks)} chunks...")
        chunk_embeddings = embeddings.embed_documents(chunks)
        
        # 3. Chuẩn bị metadata cho từng chunk
        base_meta = {
            "document_id": doc_id,
            "title": metadata.get("title", "Không có tiêu đề"),
            "tieu_de": metadata.get("title", "Không có tiêu đề"),
            "author": metadata.get("author", ""),
            "tac_gia": metadata.get("author", ""),
            "source": metadata.get("source_url", ""),
            "nguon": metadata.get("source_url", ""),
            "year": metadata.get("year", ""),
            "nam": metadata.get("year", ""),
            "tags": ",".join(metadata.get("tags", [])) if metadata.get("tags") else "",
            "processed_at": datetime.now().isoformat(),
            "collection": collection_name,
        }
        
        chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        chunk_metadatas = [
            {**base_meta, "chunk_index": i, "total_chunks": len(chunks)}
            for i in range(len(chunks))
        ]
        
        # 4. Upsert vào ChromaDB
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"description": f"Knowledge base: {collection_name}"}
        )
        
        collection.upsert(
            ids=chunk_ids,
            documents=chunks,
            embeddings=chunk_embeddings,
            metadatas=chunk_metadatas,
        )
        
        new_count = collection.count()
        
        logger.info(
            f"[Process] ✅ Hoàn tất | "
            f"Doc ID: {doc_id} | "
            f"Chunks: {len(chunks)} | "
            f"Collection total: {new_count}"
        )
        
        return {
            "status": "success",
            "document_id": doc_id,
            "collection": collection_name,
            "total_chunks": len(chunks),
            "collection_total_docs": new_count,
            "metadata": base_meta,
        }
        
    except Exception as e:
        logger.error(f"[Process] ❌ Lỗi xử lý tài liệu: {e}")
        return {"status": "error", "message": str(e)}


async def process_batch(
    documents: list[dict],
    collection_name: str = "nghien_cuu_khoa_hoc",
) -> dict:
    """
    Xử lý nhiều tài liệu cùng lúc (cho n8n batch webhook).
    
    Args:
        documents: Danh sách [{"content": "...", "metadata": {...}}, ...]
        collection_name: Tên collection trong ChromaDB
    
    Returns:
        dict: Kết quả xử lý batch
    """
    logger.info(f"[Batch] Bắt đầu xử lý {len(documents)} tài liệu")
    
    results = []
    success_count = 0
    error_count = 0
    
    for i, doc in enumerate(documents):
        content = doc.get("content", "")
        metadata = doc.get("metadata", {})
        
        logger.info(f"[Batch] Xử lý {i+1}/{len(documents)}: {metadata.get('title', 'N/A')[:50]}")
        
        result = await process_document(
            content=content,
            metadata=metadata,
            collection_name=collection_name,
        )
        
        results.append(result)
        if result["status"] == "success":
            success_count += 1
        else:
            error_count += 1
    
    logger.info(f"[Batch] ✅ Hoàn tất: {success_count} thành công, {error_count} lỗi")
    
    return {
        "status": "completed",
        "total": len(documents),
        "success": success_count,
        "errors": error_count,
        "results": results,
    }


def get_collection_stats(collection_name: str = "nghien_cuu_khoa_hoc") -> dict:
    """Lấy thống kê collection trong ChromaDB."""
    try:
        client = get_chroma_client()
        collection = client.get_or_create_collection(name=collection_name)
        count = collection.count()
        
        return {
            "collection": collection_name,
            "total_documents": count,
            "status": "connected",
        }
    except Exception as e:
        return {
            "collection": collection_name,
            "total_documents": 0,
            "status": f"error: {str(e)}",
        }
