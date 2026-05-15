# Hướng dẫn Clone N8N Workflow — Chế độ Ngrok Test

Tài liệu này hướng dẫn cách tạo nhánh test của n8n workflow,
trỏ về **backend local qua ngrok** thay vì production online.

---

## Sơ đồ so sánh

```
[PRODUCTION]           [LOCAL TEST]
n8n (online)           n8n (online, clone workflow)
     ↓                       ↓
bavassistant.io.vn     ngrok-url.ngrok-free.app
     ↓                       ↓
FastAPI (VPS)          FastAPI (localhost:8000)
     ↓                       ↓
ChromaDB/MinIO (VPS)   ChromaDB/MinIO (localhost Docker)
```

---

## Bước 1: Khởi động Local Stack

```batch
# Cách 1: Dùng script có sẵn (khuyến nghị)
D:\Graduation_Thesis\start_ngrok_test.bat

# Cách 2: Manual
ngrok-bin\ngrok.exe http 8000 --region=ap
```

Sau khi ngrok chạy, lấy URL:
```batch
.venv\Scripts\python.exe scripts\get_ngrok_url.py
```

Output mẫu:
```
✅ Ngrok URL hiện tại: https://abc123-def456.ngrok-free.app
✅ Health check OK
✅ ChromaDB OK: 7 collections, 1234 chunks tổng
```

---

## Bước 2: Clone Workflow trong N8N

1. Mở **https://scraping.n8nbav.space**
2. Vào workflow production đang dùng
3. Nhấn nút **⋮ (3 chấm)** → **Duplicate**
4. Đổi tên workflow clone: thêm prefix `[LOCAL]` — ví dụ: `[LOCAL] Scrape JD Workflow`
5. **Tắt** workflow clone (toggle OFF) để tránh chạy song song

---

## Bước 3: Thay URL trong Workflow Clone

Trong mỗi **node HTTP Request** của workflow clone:

| Thay | Giá trị |
|------|---------|
| **URL** | `https://bavassistant.io.vn` → `https://xxxx.ngrok-free.app` |
| **Header X-API-Key** | Giữ nguyên: `BAV_Secret_2026_###` |
| **Collection name** | Giữ nguyên (BAV_PascalCase) |

### Các node cần đổi URL:

```
Node: "Ingest Document"
  URL cũ:  https://bavassistant.io.vn/api/v1/pipeline/quick-ingest
  URL mới: https://xxxx.ngrok-free.app/api/v1/pipeline/quick-ingest

Node: "Ingest Research Paper"  
  URL cũ:  https://bavassistant.io.vn/api/v1/research/admin/ingest
  URL mới: https://xxxx.ngrok-free.app/api/v1/research/admin/ingest

Node: "Send Email"
  URL cũ:  https://bavassistant.io.vn/api/v1/agents/job/send-email
  URL mới: https://xxxx.ngrok-free.app/api/v1/agents/job/send-email
```

> **Lưu ý Ngrok Free:** Khi truy cập lần đầu qua ngrok, browser hiện trang cảnh báo.
> Để bypass trong HTTP Request, thêm header: `ngrok-skip-browser-warning: 1`

---

## Bước 4: Test Workflow Clone

1. Trong workflow clone → **Execute Workflow** (test thủ công)
2. Xem log request/response tại: **http://localhost:4040** (Ngrok Inspector)
3. Xem API docs tại: **https://xxxx.ngrok-free.app/docs**
4. Xem Swagger để test trực tiếp: thêm header `X-API-Key: BAV_Secret_2026_###`

---

## Bước 5: Kết thúc test

1. Tắt workflow clone trong n8n (toggle OFF)
2. Đóng cửa sổ ngrok (`Ctrl+C`)
3. Workflow production không bị ảnh hưởng

---

## Troubleshooting

| Lỗi | Nguyên nhân | Giải pháp |
|-----|-------------|-----------|
| `403 Forbidden` | Sai API Key | Kiểm tra `X-API-Key: BAV_Secret_2026_###` |
| `Connection refused` | Backend chưa chạy | Chạy `python server/main.py` |
| `Ngrok URL not found` | Ngrok chưa start | Chạy `ngrok.exe http 8000` |
| `502 Bad Gateway` | Backend crash | Xem log trong cửa sổ "BAV Backend [LOCAL]" |
| Ngrok warning page | Ngrok free tier | Thêm header `ngrok-skip-browser-warning: 1` |

---

## Lưu ý quan trọng

> ⚠️ **URL ngrok thay đổi mỗi lần restart** (free tier). Phải cập nhật lại trong n8n clone workflow sau mỗi lần khởi động ngrok.
>
> ✅ **Workflow production** (`bavassistant.io.vn`) **không bị ảnh hưởng** khi test local.
>
> 🔑 **API Key** giữ nguyên giữa production và local (cùng key).
