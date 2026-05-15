"""
Script xem dữ liệu trong ChromaDB — chạy thủ công để debug.
Usage:
    python scripts/view_chromadb.py
"""
import chromadb
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.core.config import settings

client = chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)

print("\n===== 📦 CHROMADB COLLECTIONS =====")
collections = client.list_collections()
for col in collections:
    print(f"  • {col.name} — {col.count()} documents")

print("\n===== 🔍 XEM CHI TIẾT =====")
collection_name = input("\nNhập tên collection muốn xem (Enter = hvnh_knowledge_base): ").strip()
if not collection_name:
    collection_name = "hvnh_knowledge_base"

try:
    col = client.get_collection(collection_name)
    total = col.count()
    print(f"\n📊 Collection '{collection_name}': {total} chunks tổng cộng")

    limit = int(input(f"Xem bao nhiêu chunks? (Enter = 5): ") or "5")

    results = col.get(
        limit=limit,
        include=["documents", "metadatas"]
    )

    docs = results.get("documents", [])
    metas = results.get("metadatas", [])
    ids = results.get("ids", [])

    for i, (doc_id, doc, meta) in enumerate(zip(ids, docs, metas)):
        print(f"\n{'='*60}")
        print(f"[Chunk {i+1}] ID: {doc_id[:20]}...")
        print(f"📌 Title   : {meta.get('title', 'N/A')[:80]}")
        print(f"📂 Doc Type: {meta.get('doc_type', 'N/A')}")
        print(f"🔗 Source  : {meta.get('source', 'N/A')[:60]}")
        print(f"📅 Date    : {meta.get('published_date', 'N/A')}")
        print(f"📝 Content ({len(doc)} chars):")
        print(f"   {doc[:300]}...")

except Exception as e:
    print(f"❌ Lỗi: {e}")
