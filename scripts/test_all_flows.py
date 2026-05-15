"""
Script test toan bo luong he thong local truoc khi day len VPS.
Chay: python -X utf8 scripts/test_all_flows.py
"""
import sys
import json
import time
import warnings
warnings.filterwarnings("ignore")

import httpx

BASE = "http://localhost:8000"
API_KEY = "BAV_Secret_2026_###"
HEADERS_ADMIN = {"X-API-Key": API_KEY, "Content-Type": "application/json"}

PASS = "[PASS]"
FAIL = "[FAIL]"
SKIP = "[SKIP]"
WARN = "[WARN]"

results = []

def log(status, name, detail=""):
    icon = {"PASS": "✅", "FAIL": "❌", "SKIP": "⏭️ ", "WARN": "⚠️ "}.get(status, "  ")
    line = f"  {icon} {name}"
    if detail:
        line += f" — {detail}"
    print(line)
    results.append({"status": status, "name": name, "detail": detail})

def section(title):
    print(f"\n{'─'*55}")
    print(f"  {title}")
    print('─'*55)

def test_get(label, url, headers=None, expect_key=None, timeout=10):
    try:
        r = httpx.get(url, headers=headers or {}, timeout=timeout,
                      follow_redirects=True)
        if r.status_code == 200:
            data = r.json() if r.headers.get("content-type","").startswith("application/json") else {}
            detail = f"HTTP 200"
            if expect_key and isinstance(data, dict):
                detail += f" | {expect_key}={data.get(expect_key, 'N/A')}"
            log("PASS", label, detail)
            return data
        else:
            log("FAIL", label, f"HTTP {r.status_code}: {r.text[:80]}")
            return None
    except Exception as e:
        log("FAIL", label, str(e)[:80])
        return None

def test_post(label, url, body, headers=None, timeout=30):
    try:
        r = httpx.post(url, json=body, headers=headers or HEADERS_ADMIN,
                       timeout=timeout, follow_redirects=True)
        if r.status_code in (200, 201):
            data = r.json() if r.headers.get("content-type","").startswith("application/json") else {}
            log("PASS", label, f"HTTP {r.status_code}")
            return data
        else:
            log("FAIL", label, f"HTTP {r.status_code}: {r.text[:100]}")
            return None
    except Exception as e:
        log("FAIL", label, str(e)[:80])
        return None

def get_jwt_token():
    """Lay JWT token bang tai khoan admin demo."""
    try:
        r = httpx.post(f"{BASE}/api/v1/auth/login",
                       data={"username": "admin@hvnh.edu.vn", "password": "admin123"},
                       timeout=10, follow_redirects=True)
        if r.status_code == 200:
            token = r.json().get("access_token", "")
            if token:
                return token
        # Thu cach khac
        r2 = httpx.post(f"{BASE}/api/v1/auth/login",
                        json={"email": "admin@hvnh.edu.vn", "password": "admin123"},
                        timeout=10, follow_redirects=True)
        if r2.status_code == 200:
            return r2.json().get("access_token", "")
    except:
        pass
    return None

# ============================================================
print()
print("=" * 55)
print("  BAV LOCAL SYSTEM TEST — Kiem tra truoc khi deploy VPS")
print("=" * 55)
start_time = time.time()

# ── 1. HEALTH & INFRASTRUCTURE ────────────────────────────
section("1. HEALTH & INFRASTRUCTURE")
test_get("Backend Health", f"{BASE}/health", expect_key="status")
test_get("ChromaDB Collections", f"{BASE}/api/v1/pipeline/collections", HEADERS_ADMIN)
test_get("Admin Health Services", f"{BASE}/api/v1/admin/health", HEADERS_ADMIN)

# ── 2. AUTH ───────────────────────────────────────────────
section("2. AUTHENTICATION")
token = get_jwt_token()
if token:
    log("PASS", "Login admin@hvnh.edu.vn", f"Token: {token[:20]}...")
    AUTH = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
else:
    log("WARN", "Login admin@hvnh.edu.vn", "Could not get token — user tests may fail")
    AUTH = {}

# ── 3. CHROMADB DATA CHECK ────────────────────────────────
section("3. CHROMADB DATA")
try:
    import chromadb
    client = chromadb.HttpClient(host="localhost", port=8005)
    collections = {c.name: c.count() for c in client.list_collections()}
    required = {
        "BAV_Knowledge_Base": 10,
        "BAV_Regulations": 5,
        "BAV_Events": 5,
        "BAV_Scholarships": 1,
        "BAV_IT_Knowledge_Base": 5,
        "BAV_Job_JD_Cache": 1,
    }
    for col, min_count in required.items():
        count = collections.get(col, 0)
        if count >= min_count:
            log("PASS", f"ChromaDB {col}", f"{count} chunks")
        elif count > 0:
            log("WARN", f"ChromaDB {col}", f"only {count} chunks (expected >={min_count})")
        else:
            log("FAIL", f"ChromaDB {col}", "EMPTY — can ingest: python -m server.services.event_ingest")

    # Research Papers rieng
    rp = collections.get("BAV_Research_Papers", 0)
    if rp == 0:
        log("WARN", "ChromaDB BAV_Research_Papers", "EMPTY — OK neu chua co papers")
    else:
        log("PASS", "ChromaDB BAV_Research_Papers", f"{rp} chunks")

except Exception as e:
    log("FAIL", "ChromaDB Client", str(e)[:80])

# ── 4. PIPELINE / ADMIN API ───────────────────────────────
section("4. PIPELINE & ADMIN API")
test_get("GET /pipeline/collections", f"{BASE}/api/v1/pipeline/collections", HEADERS_ADMIN)
test_get("GET /pipeline/peek/BAV_Events",
         f"{BASE}/api/v1/pipeline/peek/BAV_Events?limit=2", HEADERS_ADMIN)
test_get("GET /pipeline/search/BAV_Regulations",
         f"{BASE}/api/v1/pipeline/search/BAV_Regulations?q=quy+che&limit=2", HEADERS_ADMIN)

# ── 5. AGENT FLOWS ─────────────────────────────────────────
section("5. AGENT FLOWS (RAG)")

if AUTH:
    # 5a. Regulation Agent
    data = test_post("Regulation Agent — hoi ve quy che",
                     f"{BASE}/api/v1/agents/regulation/chat",
                     {"message": "Dieu kien xet tot nghiep la gi?", "session_id": "test_local_001"},
                     headers=AUTH, timeout=60)
    if data and data.get("response"):
        resp_len = len(data["response"])
        log("PASS", "Regulation Agent — co response", f"{resp_len} chars")
    elif data:
        log("WARN", "Regulation Agent — response rong", str(data)[:80])

    # 5b. Event Agent
    data = test_post("Event Agent — hoi su kien",
                     f"{BASE}/api/v1/agents/event/chat",
                     {"message": "Sự kiện nào sắp diễn ra tháng 5?", "session_id": "test_local_002"},
                     headers=AUTH, timeout=60)
    if data and data.get("response"):
        log("PASS", "Event Agent — co response", f"{len(data['response'])} chars")

    # 5c. Scholarship Agent
    data = test_post("Scholarship Agent — tinh hoc bong",
                     f"{BASE}/api/v1/agents/scholarship/chat",
                     {"message": "GPA 3.5 diem ren luyen 85, toi co hoc bong khong?",
                      "session_id": "test_local_003"},
                     headers=AUTH, timeout=60)
    if data and data.get("response"):
        log("PASS", "Scholarship Agent — co response", f"{len(data['response'])} chars")

    # 5d. IT Study Agent
    data = test_post("IT Study Agent — hoi Python",
                     f"{BASE}/api/v1/agents/it-study/chat",
                     {"message": "Python la gi?", "session_id": "test_local_004"},
                     headers=AUTH, timeout=60)
    if data and data.get("response"):
        log("PASS", "IT Study Agent — co response", f"{len(data['response'])} chars")
else:
    log("SKIP", "Agent flows", "Khong co JWT token — bo qua")

# ── 6. MINIO ─────────────────────────────────────────────
section("6. MINIO STORAGE")
try:
    from server.core.minio_client import minio_client
    buckets = [b.name for b in minio_client.client.list_buckets()]
    if buckets:
        log("PASS", "MinIO list_buckets", f"{len(buckets)} buckets: {', '.join(buckets)}")
        required_buckets = ["hvnh-documents"]
        for b in required_buckets:
            if b in buckets:
                log("PASS", f"MinIO bucket '{b}'", "exists")
            else:
                log("WARN", f"MinIO bucket '{b}'", "missing — se tu tao khi upload")
    else:
        log("WARN", "MinIO", "Khong co bucket nao — can chay setup_minio.py")
except Exception as e:
    log("FAIL", "MinIO client", str(e)[:80])

# ── 7. QUICK INGEST TEST ──────────────────────────────────
section("7. QUICK INGEST (Pipeline)")
test_post("Quick Ingest — test document",
          f"{BASE}/api/v1/pipeline/quick-ingest",
          {
              "collection": "BAV_Knowledge_Base",
              "text": "Day la tai lieu test. Hoc vien Ngan hang Viet Nam (HVNH) la truong dai hoc chuyen nganh tai chinh ngan hang hang dau Viet Nam.",
              "source": "test://local-test-001",
              "doc_type": "test",
              "title": "Test Document Local"
          },
          headers=HEADERS_ADMIN,
          timeout=15)

# ── 8. CHAT HISTORY ───────────────────────────────────────
section("8. CHAT HISTORY")
if AUTH:
    test_get("GET Chat History", f"{BASE}/api/v1/chat/history?limit=5", AUTH)
else:
    log("SKIP", "Chat History", "Khong co JWT")

# ── SUMMARY ──────────────────────────────────────────────
section("SUMMARY")
passed = sum(1 for r in results if r["status"] == "PASS")
failed = sum(1 for r in results if r["status"] == "FAIL")
warned = sum(1 for r in results if r["status"] == "WARN")
skipped = sum(1 for r in results if r["status"] == "SKIP")
elapsed = time.time() - start_time

print(f"  ✅ PASS:  {passed}")
print(f"  ❌ FAIL:  {failed}")
print(f"  ⚠️  WARN:  {warned}")
print(f"  ⏭️  SKIP:  {skipped}")
print(f"  ⏱️  Time:  {elapsed:.1f}s")
print()

if failed == 0:
    print("  🎉 TAT CA LUONG OK — SAN SANG DEPLOY LEN VPS!")
elif failed <= 2:
    print("  ⚠️  CO MOT SO LOI NHO — Xem chi tiet o tren de sua")
else:
    print("  ❌ NHIEU LOI — Can fix truoc khi deploy")

print()

# Chi in cac FAIL de de xu ly
if failed > 0:
    print("  [CAC LUONG LOI CAN SUA]")
    for r in results:
        if r["status"] == "FAIL":
            print(f"    • {r['name']}: {r['detail']}")
    print()
