"""
=============================================================
TEST SCRIPT — Kiểm tra tất cả agent trước khi commit
=============================================================

Mục tiêu kiểm tra:
  1. Stream KHÔNG bị lặp response (bug đã fix)
  2. Chỉ nhận tokens từ node 'agent', KHÔNG nhận từ critic/guide/reviewer
  3. Đủ event types: token, tool_start, tool_end, done
  4. Mỗi agent KHÔNG crash khi chạy

Cách chạy:
  cd D:/Graduation_Thesis
  python -m scripts.test_agents_stream

Yêu cầu:
  - Docker containers đang chạy (postgres, chromadb, minio)
  - File .env đã cấu hình đúng OPENAI_API_KEY
=============================================================
"""

import asyncio
import sys
import os
import time

# Fix Windows encoding cho emoji
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Đảm bảo import đúng từ root project
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ─── ANSI colors ────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
BLUE   = "\033[94m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

def ok(msg):    print(f"  {GREEN}✅ {msg}{RESET}")
def fail(msg):  print(f"  {RED}❌ {msg}{RESET}")
def warn(msg):  print(f"  {YELLOW}⚠️  {msg}{RESET}")
def info(msg):  print(f"  {CYAN}ℹ️  {msg}{RESET}")

# ─── Test cases định nghĩa cho từng agent ──────────────────
AGENT_TESTS = [
    {
        "name": "IT Study Agent",
        "emoji": "💻",
        "stream_func": "bav_it_study_agent.stream_it_study_agent",
        "kwargs": {
            "query": "Python là gì? Giải thích ngắn gọn.",
            "chat_history": []
        },
        "has_critic": True,   # có guide_node → dễ bị lặp
    },
    {
        "name": "Regulation Agent",
        "emoji": "📋",
        "stream_func": "bav_regulation_agent.stream_regulation_agent",
        "kwargs": {
            "query": "Điều kiện xét học bổng là gì?",
            "chat_history": []
        },
        "has_critic": True,
    },
    {
        "name": "Research Agent",
        "emoji": "🔬",
        "stream_func": "bav_research_agent.stream_research_agent",
        "kwargs": {
            "query": "Tìm tài liệu về fintech tại Việt Nam.",
            "chat_history": []
        },
        "has_critic": True,
    },
    {
        "name": "Job Agent",
        "emoji": "💼",
        "stream_func": "bav_job_agent.stream_evaluate_cv_vs_jd",
        "kwargs": {
            "query": "Tìm việc làm thực tập ngành ngân hàng.",
            "cv_text": "",
            "chat_history": []
        },
        "has_critic": True,
    },
    {
        "name": "Scholarship Agent",
        "emoji": "🎓",
        "stream_func": "bav_scholarship_agent.stream_scholarship_agent",
        "kwargs": {
            "query": "Có học bổng nào cho sinh viên giỏi không?",
            "chat_history": []
        },
        "has_critic": False,
    },
    {
        "name": "Event Agent",
        "emoji": "🗓️",
        "stream_func": "bav_event_agent.stream_event_agent",
        "kwargs": {
            "query": "Có sự kiện gì sắp diễn ra tại HVNH không?",
            "chat_history": []
        },
        "has_critic": False,
    },
]

# ─── Hàm import dynamic agent stream function ──────────────
def import_stream_func(dotted_path: str):
    """Import stream function theo đường dẫn dạng 'module.function'."""
    module_name, func_name = dotted_path.rsplit(".", 1)
    full_module = f"server.agents.{module_name}"
    import importlib
    mod = importlib.import_module(full_module)
    return getattr(mod, func_name)

# ─── Core test logic ────────────────────────────────────────
async def test_agent(test_case: dict) -> dict:
    """
    Chạy một agent và kiểm tra:
    - Không bị lặp response (token count hợp lý)
    - Có nhận được tokens
    - Stream kết thúc đúng (có event 'done')
    - Không crash
    """
    name    = test_case["name"]
    emoji   = test_case["emoji"]
    kwargs  = test_case["kwargs"]

    print(f"\n{BOLD}{BLUE}{'─'*55}{RESET}")
    print(f"{BOLD}{emoji}  Testing: {name}{RESET}")
    print(f"{'─'*55}")
    info(f"Query: \"{kwargs.get('query', kwargs.get('text', ''))[:60]}\"")

    result = {
        "name": name,
        "passed": False,
        "token_count": 0,
        "event_types": [],
        "response_text": "",
        "duration": 0,
        "error": None,
    }

    try:
        stream_func = import_stream_func(test_case["stream_func"])
        start = time.time()

        token_parts = []
        event_types_seen = set()

        async for event in stream_func(**kwargs):
            etype = event.get("type", "unknown")
            event_types_seen.add(etype)

            if etype == "token":
                token_parts.append(event.get("content", ""))
            elif etype == "tool_start":
                info(f"Tool called: {event.get('tool', '?')}")
            elif etype == "done":
                break
            elif etype == "error":
                result["error"] = event.get("message", "unknown error")
                break

        result["duration"]     = round(time.time() - start, 2)
        result["token_count"]  = len(token_parts)
        result["event_types"]  = list(event_types_seen)
        result["response_text"] = "".join(token_parts)

        # ── Kiểm tra các tiêu chí ──────────────────────────
        checks_passed = True

        # [1] Phải có tokens
        if result["token_count"] > 0:
            ok(f"Nhận được {result['token_count']} token chunks")
        else:
            fail("KHÔNG nhận được token nào!")
            checks_passed = False

        # [2] Phải có event 'done'
        if "done" in event_types_seen:
            ok("Stream kết thúc đúng với event 'done'")
        else:
            fail("KHÔNG có event 'done' — stream có thể bị treo")
            checks_passed = False

        # [3] Không crash (nếu có lỗi thì đã catch ở trên)
        if result["error"] is None:
            ok("Không có lỗi runtime")
        else:
            fail(f"Có lỗi: {result['error']}")
            checks_passed = False

        # [4] Kiểm tra lặp — response không nên dài bất thường
        # Nếu bị lặp, token_count thường > 3x so với bình thường
        response_len = len(result["response_text"])
        if response_len < 15000:
            ok(f"Độ dài response hợp lý: {response_len} chars")
        else:
            warn(f"Response rất dài ({response_len} chars) — có thể bị lặp, kiểm tra thủ công")

        # [5] Agent có critic → cảnh báo nếu response bị lặp đoạn
        if test_case.get("has_critic") and result["response_text"]:
            # Kiểm tra đơn giản: nếu 200 chars đầu xuất hiện lại trong nửa sau → có thể bị lặp
            text = result["response_text"]
            first_chunk = text[:200].strip()
            if len(text) > 400 and first_chunk and first_chunk in text[400:]:
                fail("CẢNH BÁO: Phát hiện đoạn text bị lặp lại — bug stream filter chưa fix!")
                checks_passed = False
            else:
                ok("Không phát hiện lặp response")

        info(f"Thời gian: {result['duration']}s | Events: {sorted(event_types_seen)}")

        # Preview response
        preview = result["response_text"][:300].replace("\n", " ")
        print(f"\n  {YELLOW}📝 Preview:{RESET} {preview}{'...' if len(result['response_text']) > 300 else ''}")

        result["passed"] = checks_passed

    except ImportError as e:
        fail(f"Import error: {e}")
        result["error"] = str(e)
    except Exception as e:
        fail(f"Exception: {type(e).__name__}: {e}")
        result["error"] = str(e)

    return result


# ─── Test Router Agent (không stream) ───────────────────────
async def test_router_agent() -> dict:
    """Test router agent phân luồng đúng."""
    print(f"\n{BOLD}{BLUE}{'─'*55}{RESET}")
    print(f"{BOLD}🔀  Testing: Router Agent{RESET}")
    print(f"{'─'*55}")

    result = {"name": "Router Agent", "passed": False, "error": None}

    try:
        from server.agents.bav_router_agent import route_query

        test_cases = [
            ("tìm việc làm thực tập ngân hàng", "job"),
            ("điều kiện xét học bổng như thế nào", "regulation"),
            ("tìm tài liệu về lãi suất và fintech", "research"),
        ]

        all_ok = True
        for query, expected_agent in test_cases:
            routing = await route_query(query=query)
            actual = routing.get("agent", "unknown")
            conf   = routing.get("confidence", 0)
            if actual == expected_agent:
                ok(f"'{query[:40]}' → {actual} (conf={conf:.2f})")
            else:
                fail(f"'{query[:40]}' → {actual} (expected: {expected_agent}, conf={conf:.2f})")
                all_ok = False

        result["passed"] = all_ok

    except Exception as e:
        fail(f"Exception: {e}")
        result["error"] = str(e)

    return result


# ─── Main runner ────────────────────────────────────────────
async def main():
    print(f"\n{BOLD}{'='*55}")
    print("  [TEST] HVNH AGENT TEST SUITE -- Pre-commit Check")
    print(f"{'='*55}{RESET}")
    print(f"  Đang kiểm tra {len(AGENT_TESTS) + 1} agents...")

    all_results = []

    # Test router
    router_result = await test_router_agent()
    all_results.append(router_result)

    # Test từng agent stream
    for test_case in AGENT_TESTS:
        result = await test_agent(test_case)
        all_results.append(result)
        # Dừng 1s giữa các test để tránh rate limit
        await asyncio.sleep(1)

    # ── Summary ─────────────────────────────────────────────
    print(f"\n{BOLD}{'='*55}")
    print("  📊 KẾT QUẢ TỔNG HỢP")
    print(f"{'='*55}{RESET}")

    passed = [r for r in all_results if r["passed"]]
    failed = [r for r in all_results if not r["passed"]]

    for r in all_results:
        status = f"{GREEN}PASS{RESET}" if r["passed"] else f"{RED}FAIL{RESET}"
        error  = f" — {r.get('error', '')[:60]}" if r.get("error") else ""
        print(f"  [{status}] {r['name']}{error}")

    print(f"\n{BOLD}  Kết quả: {len(passed)}/{len(all_results)} agents passed{RESET}")

    if failed:
        print(f"\n{RED}{BOLD}  [FAIL] CAC AGENT CHUA DAT -- KHONG nen commit!{RESET}")
        for r in failed:
            print(f"    - {r['name']}: {r.get('error', 'Xem chi tiet o tren')}")
        sys.exit(1)
    else:
        print(f"\n{GREEN}{BOLD}  [PASS] TAT CA PASSED -- An toan de commit!{RESET}")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
