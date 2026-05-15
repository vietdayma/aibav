"""Test /quick-ingest endpoint voi tung collection."""
import requests

BASE = "http://localhost:8000/api/v1/pipeline"
HEADERS = {"X-API-Key": "BAV_Secret_2026_###"}

SAMPLE_TEXT = "Day la van ban test thu nghiem voi noi dung du de tao chunk. " * 20

tests = [
    ("BAV_Knowledge_Base",  "quy_che",    "Quy che & Van ban"),
    ("BAV_Regulations",     "thong_bao",  "Thong bao & Chinh sach"),
    ("BAV_Events",          "event",      "Su kien & Hoi thao"),
    ("BAV_Scholarships",    "scholarship","Hoc bong sinh vien"),
    ("BAV_Research_Papers", "research",   "Nghien cuu KH"),
]

print("=" * 65)
print("TEST: /quick-ingest routing vao tung ChromaDB collection")
print("=" * 65)

all_ok = True
for collection, doc_type, label in tests:
    try:
        resp = requests.post(
            f"{BASE}/quick-ingest",
            data={
                "collection": collection,
                "doc_type": doc_type,
                "raw_text": SAMPLE_TEXT,
                "source": f"test_{doc_type}",
                "chunk_size": "300",
            },
            headers=HEADERS,
            timeout=30,
        )
        if resp.status_code == 200:
            d = resp.json()
            chunks = d.get("chunks_committed", "?")
            status = d.get("status", "?")
            coll   = d.get("collection", "?")
            print(f"[OK] {label}")
            print(f"     collection : {coll}")
            print(f"     chunks     : {chunks}")
            print(f"     status     : {status}")
        else:
            all_ok = False
            print(f"[ERR {resp.status_code}] {label}")
            print(f"     {resp.text[:200]}")
    except Exception as e:
        all_ok = False
        print(f"[EXC] {label}: {e}")
    print()

print("=" * 65)

# Verify counts in ChromaDB
print("\nVerify ChromaDB sau ingest:")
print("-" * 40)
try:
    import sys
    sys.path.insert(0, "d:/Graduation_Thesis")
    from dotenv import load_dotenv
    load_dotenv("d:/Graduation_Thesis/.env")
    from server.core.config import settings
    import chromadb
    client = chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)
    for collection, _, label in tests:
        try:
            col = client.get_collection(collection)
            print(f"[DB] {label}: {col.count()} docs")
        except Exception as e:
            print(f"[DB] {label}: ERROR - {e}")
except Exception as e:
    print(f"Cannot connect to ChromaDB: {e}")
