import httpx
import sys

API_URL = "http://localhost:8000/api/v1"

def test_pipeline():
    print("Testing health endpoint...")
    resp = httpx.get(f"{API_URL}/health")
    if resp.status_code == 200:
        print("Health OK")
    else:
        print(f"Health check failed: {resp.status_code}")
        sys.exit(1)
        
    print("\nTesting chat endpoint (End-to-End Query)...")
    payload = {
        "session_id": "test_integration_001",
        "agent": "bav_regulation",
        "query": "Quy chế học vụ đối với sinh viên bị cảnh cáo kết quả học tập là gì?",
        "stream": False
    }
    
    resp = httpx.post(f"{API_URL}/agents/chat", json=payload, timeout=60.0)
    if resp.status_code == 200:
        data = resp.json()
        print(f"Agent Response: {data.get('response', '')[:200]}...")
        if "sources" in data and len(data["sources"]) > 0:
            print("=> Valid RAG response with sources cited.")
        else:
            print("=> No sources cited, might fall back to LLM knowledge.")
        print("Integration Test Passed! \u2705")
    else:
        print(f"Chat test failed: {resp.status_code} - {resp.text}")
        sys.exit(1)

if __name__ == "__main__":
    test_pipeline()
