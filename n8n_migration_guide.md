# Hướng dẫn Cấu hình n8n kết nối Backend Production

Tài liệu này hướng dẫn cách kết nối hệ thống n8n tại `https://scraping.n8nbav.space` với Backend FastAPI tại `https://bavassistant.io.vn`.

## 1. Thông số kết nối quan trọng
- **Backend URL:** `https://bavassistant.io.vn`
- **Security Header:** `X-API-Key`
- **API Key Value:** `BAV_Secret_2026_###` (Cần khớp với `N8N_API_KEY` trong file `.env` của server)

## 2. Cấu hình các Node HTTP Request trong n8n

### Bước 1: Cập nhật URL & Bảo mật
Trong mỗi node HTTP Request gửi dữ liệu về server, thực hiện:
1.  **URL:** Thay `ngrok-free.dev` thành `https://bavassistant.io.vn`.
2.  **Authentication:** Thêm vào phần **Headers**:
    - Name: `X-API-Key`
    - Value: `BAV_Secret_2026_###`

### Bước 2: Cập nhật tên Collection (Chuẩn BAV_PascalCase)
Tại phần **Body Parameters**, cập nhật giá trị của trường `collection` theo bảng sau:

| Loại dữ liệu | Tên mới cần điền |
| :--- | :--- |
| Quy chế & Văn bản | `BAV_Knowledge_Base` |
| Quy định & Chính sách | `BAV_Regulations` |
| Sự kiện & Hội thảo | `BAV_Events` |
| Học bổng | `BAV_Scholarships` |
| Nghiên cứu khoa học | `BAV_Research_Papers` |
| Tài liệu học tập CNTT | `BAV_IT_Knowledge_Base` |
| Đối soát đạo văn | `BAV_Academic_Sources` |
| Job JD Cache | `BAV_Job_JD_Cache` |
| User CV Cache | `BAV_User_CV_Cache` |

## 3. Các Endpoint chính cho n8n
- **Nạp dữ liệu nhanh:** `POST /api/v1/pipeline/quick-ingest`
- **Nạp bài báo NCKH:** `POST /api/v1/research/admin/ingest`
- **Gửi Email (từ Server):** `POST /api/v1/agents/job/send-email`

## 4. Cấu hình chiều ngược lại (Server -> n8n)
Trên VPS chứa FastAPI, đảm bảo file `.env` đã được cập nhật URL Webhook của n8n:
- `N8N_SCRAPE_WEBHOOK_URL=https://scraping.n8nbav.space/webhook/scrape-jd`
- `N8N_SEND_EMAIL_WEBHOOK_URL=https://scraping.n8nbav.space/webhook/send-email`
