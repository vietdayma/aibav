"""
Script lấy URL Ngrok hiện tại và in ra hướng dẫn cấu hình n8n clone workflow.
Chạy sau khi ngrok đã khởi động: python scripts/get_ngrok_url.py
"""
import json
import time
import httpx
import sys

NGROK_API = "http://localhost:4040/api/tunnels"
PROD_BACKEND = "https://bavassistant.io.vn"
N8N_URL = "https://scraping.n8nbav.space"
API_KEY = "BAV_Secret_2026_###"

ENDPOINTS = [
    ("POST", "/api/v1/pipeline/quick-ingest", "Nạp dữ liệu nhanh (crawl)"),
    ("POST", "/api/v1/research/admin/ingest", "Nạp bài báo NCKH"),
    ("POST", "/api/v1/agents/job/send-email", "Gửi Email ứng viên"),
    ("GET",  "/api/v1/pipeline/collections", "Kiểm tra ChromaDB collections"),
    ("GET",  "/health", "Health check"),
]

def get_ngrok_url(retries=5):
    """Lấy public URL từ Ngrok API."""
    for attempt in range(retries):
        try:
            resp = httpx.get(NGROK_API, timeout=3)
            tunnels = resp.json().get("tunnels", [])
            for t in tunnels:
                if t.get("proto") == "https":
                    return t["public_url"]
            # fallback http
            for t in tunnels:
                if t.get("proto") == "http":
                    return t["public_url"]
        except Exception as e:
            if attempt < retries - 1:
                print(f"  Chờ Ngrok khởi động... ({attempt+1}/{retries})")
                time.sleep(2)
            else:
                print(f"  ❌ Không lấy được Ngrok URL: {e}")
                print(f"  Đảm bảo Ngrok đang chạy và truy cập được: {NGROK_API}")
                return None
    return None

def main():
    print()
    print("=" * 65)
    print("  BAV NGROK TEST — Hướng dẫn cấu hình n8n Clone Workflow")
    print("=" * 65)
    
    print("\n🔍 Đang lấy Ngrok URL...")
    ngrok_url = get_ngrok_url()
    
    if not ngrok_url:
        print("\n⚠️  Không lấy được URL. Khởi động ngrok trước:")
        print("   ngrok-bin\\ngrok.exe http 8000 --region=ap")
        sys.exit(1)
    
    print(f"\n✅ Ngrok URL hiện tại: {ngrok_url}")
    print()
    print("─" * 65)
    print("📋 THAY THẾ URL TRONG N8N CLONE WORKFLOW:")
    print("─" * 65)
    print(f"  URL cũ (Production) : {PROD_BACKEND}")
    print(f"  URL mới (Ngrok Test): {ngrok_url}")
    print()
    print("📍 Danh sách endpoint cần đổi URL:")
    print()
    for method, path, desc in ENDPOINTS:
        prod_url = f"{PROD_BACKEND}{path}"
        local_url = f"{ngrok_url}{path}"
        print(f"  [{method}] {desc}")
        print(f"    Cũ : {prod_url}")
        print(f"    Mới: {local_url}")
        print()
    
    print("─" * 65)
    print("🔑 HEADER GIỮ NGUYÊN (không đổi):")
    print(f"  X-API-Key: {API_KEY}")
    print()
    print("─" * 65)
    print("🧪 QUICK TEST — Kiểm tra backend local qua ngrok:")
    print()
    
    # Test health endpoint
    health_url = f"{ngrok_url}/health"
    try:
        r = httpx.get(health_url, timeout=5, headers={"ngrok-skip-browser-warning": "1"})
        if r.status_code == 200:
            print(f"  ✅ Health check OK: {health_url}")
            data = r.json()
            print(f"     Status: {data.get('status', 'unknown')}")
        else:
            print(f"  ⚠️  Health check trả về {r.status_code}: {health_url}")
    except Exception as e:
        print(f"  ❌ Health check lỗi: {e}")
    
    # Test collections
    col_url = f"{ngrok_url}/api/v1/pipeline/collections"
    try:
        r = httpx.get(
            col_url, timeout=5,
            headers={"X-API-Key": API_KEY, "ngrok-skip-browser-warning": "1"}
        )
        if r.status_code == 200:
            cols = r.json().get("collections", [])
            total_chunks = sum(c.get("count", 0) for c in cols)
            print(f"  ✅ ChromaDB OK: {len(cols)} collections, {total_chunks} chunks tổng")
            for c in cols:
                if c.get("count", 0) > 0:
                    print(f"     📦 {c['name']}: {c['count']} chunks")
        else:
            print(f"  ⚠️  Collections API trả về {r.status_code}")
    except Exception as e:
        print(f"  ❌ Collections check lỗi: {e}")
    
    print()
    print("─" * 65)
    print("🌐 Ngrok Inspector (xem request/response):")
    print("   http://localhost:4040")
    print()
    print(f"📖 Swagger UI (test API trực tiếp):")
    print(f"   {ngrok_url}/docs")
    print()
    print(f"🔗 n8n Workflow Manager:")
    print(f"   {N8N_URL}")
    print("=" * 65)

if __name__ == "__main__":
    main()
