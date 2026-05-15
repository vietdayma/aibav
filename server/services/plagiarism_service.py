import re
import difflib
from typing import List, Dict, Any
from server.core.config import settings
from server.services.embedding_engine import advanced_rag_search
from server.core.logging_config import setup_logger

logger = setup_logger("service.plagiarism")

def clean_for_matching(text: str) -> str:
    """Loại bỏ ký tự đặc biệt, dấu câu để so sánh text thuần."""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    return " ".join(text.split())

def check_plagiarism(text: str, threshold: float = 0.5) -> Dict[str, Any]:
    """
    Quy trình kiểm tra đạo văn:
    1. Retrieval: Tìm các tài liệu tương đồng trong academic_sources qua RAG.
    2. Alignment: So khớp chi tiết từng đoạn văn (N-gram/Sequence Matching).
    3. Metrics: Tính toán % trùng lặp và phân loại nguồn.
    """
    if not text or len(text.strip()) < 50:
        return {"error": "Nội dung quá ngắn để kiểm tra."}

    # Clean input
    cleaned_input = clean_for_matching(text)
    words = cleaned_input.split()
    total_words = len(words)
    
    # 1. Tìm nguồn tương đồng (Retrieval)
    # Tìm kiếm các đoạn văn có khả năng cao là nguồn
    candidates = advanced_rag_search(
        settings.COLLECTION_ACADEMIC, 
        text, 
        n_results=10, 
        candidate_pool=30
    )
    
    if not candidates:
        return {
            "statistics": {
                "total_words": total_words,
                "clean_percent": 100.0,
                "plagiarism_percent": 0.0,
                "total_sources": 0
            },
            "sources": [],
            "segments": []
        }

    sources_map = {} # source_id -> metadata
    copied_segments = []
    total_plagiarized_words = 0
    
    # Gom nhóm candidates theo source (file_id)
    grouped_candidates = {}
    for cand in candidates:
        source_id = cand["metadata"].get("source_id") or cand["metadata"].get("source")
        if source_id not in grouped_candidates:
            grouped_candidates[source_id] = []
            sources_map[source_id] = {
                "title": cand["metadata"].get("title") or "Tài liệu không tên",
                "file_id": source_id
            }
        grouped_candidates[source_id].append(cand["document"])

    # 2. So khớp chi tiết (Alignment)
    # Chia input thành các câu hoặc đoạn nhỏ để check overlap
    input_segments = [s.strip() for s in text.split('.') if len(s.strip()) > 20]
    
    for seg_idx, segment in enumerate(input_segments):
        cleaned_seg = clean_for_matching(segment)
        if not cleaned_seg: continue
        
        is_copied = False
        matching_source_ids = []
        
        for source_id, source_docs in grouped_candidates.items():
            for doc in source_docs:
                doc_cleaned = clean_for_matching(doc)
                
                # Cải tiến: Nếu đoạn văn (segment) xuất hiện hoàn toàn bên trong doc_cleaned,
                # thì đó là đạo văn 100%. Nếu không, ta kiểm tra các câu nhỏ hơn trong doc.
                if cleaned_seg in doc_cleaned:
                    is_copied = True
                else:
                    # Sequence matching theo từng câu của doc để tránh tình trạng câu ngắn vs chunk dài
                    doc_sentences = [clean_for_matching(s.strip()) for s in doc.split('.') if len(s.strip()) > 10]
                    for d_seg in doc_sentences:
                        if not d_seg: continue
                        ratio = difflib.SequenceMatcher(None, cleaned_seg, d_seg).ratio()
                        if ratio > threshold:
                            is_copied = True
                            break
                            
                if is_copied:
                    if source_id not in matching_source_ids:
                        matching_source_ids.append(source_id)
        
        if is_copied:
            total_plagiarized_words += len(cleaned_seg.split())
            copied_segments.append({
                "stt": len(copied_segments) + 1,
                "segment": segment[:150] + "..." if len(segment) > 150 else segment,
                "sources": matching_source_ids
            })

    # 3. Tính toán Metrics
    plagiarism_percent = min(round((total_plagiarized_words / total_words) * 100, 1), 100.0)
    clean_percent = 100.0 - plagiarism_percent
    
    # Format sources for Table 2
    sources_list = []
    for s_id, s_info in sources_map.items():
        # Chỉ lấy những nguồn thực sự có đoạn trùng (nếu logic alignment chặt chẽ hơn)
        # Ở đây ta lấy hết những nguồn "có khả năng" từ RAG để match với UI (Table 2)
        sources_list.append({
            "stt": len(sources_list) + 1,
            "title": s_info["title"],
            "file_id": s_id
        })

    return {
        "statistics": {
            "total_words": total_words,
            "clean_percent": clean_percent,
            "plagiarism_percent": plagiarism_percent,
            "total_sources": len(sources_list)
        },
        "sources": sources_list,
        "segments": copied_segments
    }
