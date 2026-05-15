"""
HVNH URLs Data — Tất cả URL cần crawl từ website chính thức Học viện Ngân hàng.

Cấu trúc:
  - Mỗi URL có: url, doc_type, title, priority, crawl_interval_days
  - `doc_type` khớp với metadata filter trong ChromaDB (để Regulation Agent search đúng)
  - `priority`: 1 = cao nhất (crawl trước), 3 = thấp nhất

Dùng bởi:
  - n8n Schedule Trigger → đọc list này → crawl theo thứ tự priority
  - seed_regulation_docs.py → crawl + index tất cả vào ChromaDB lần đầu

Cập nhật danh sách này khi HVNH thêm trang mới, KHÔNG cần sửa code agent.
"""

# ───────────────────────────────────────────────────────────────
# BASE DOMAIN
# ───────────────────────────────────────────────────────────────
HVNH_BASE_URL = "https://hvnh.edu.vn"

# ───────────────────────────────────────────────────────────────
# URL CRAWL LIST
# Mỗi entry: {url, doc_type, title, priority, crawl_interval_days}
# ───────────────────────────────────────────────────────────────
HVNH_CRAWL_URLS = [

    # ── Thông báo (cập nhật liên tục) ─────────────────────────
    {
        "url": "https://hvnh.edu.vn/pdt/vn/thongbao",
        "doc_type": "thong_bao",
        "title": "Thông báo chung - HVNH",
        "priority": 1,
        "crawl_interval_days": 1,   # Crawl mỗi ngày
    },
    {
        "url": "https://hvnh.edu.vn/vi/thong-bao/thong-bao-sinh-vien",
        "doc_type": "thong_bao",
        "title": "Thông báo Sinh viên - HVNH",
        "priority": 1,
        "crawl_interval_days": 1,
    },

    # ── Văn bản / Quy chế ────────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/pdt/vn/qdhvnh",
        "doc_type": "quy_che",
        "title": "Văn bản - Quy định HVNH",
        "priority": 1,
        "crawl_interval_days": 7,
    },
    {
        "url": "https://hvnh.edu.vn/vi/dao-tao/quy-che-dao-tao",
        "doc_type": "quy_che",
        "title": "Quy chế đào tạo Đại học",
        "priority": 1,
        "crawl_interval_days": 30,
    },
    {
        "url": "https://hvnh.edu.vn/ctsv/vn/quychequydinh",
        "doc_type": "quy_che",
        "title": "Quy chế quy định",
        "priority": 1,
        "crawl_interval_days": 30,
    },
    
    # ── Sự kiện & Hội thảo ───────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/ttkt/vi/bantinhvnh",
        "doc_type": "event",
        "title": "Sự kiện Học viện Ngân hàng",
        "priority": 1,
        "crawl_interval_days": 1,
    },
    {
        "url": "https://hvnh.edu.vn/ttkt/vi/thongtinhoatdong",
        "doc_type": "event",
        "title": "Hội thảo - Tọa đàm",
        "priority": 2,
        "crawl_interval_days": 7,
    },
    # ── Học bổng ─────────────────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/ctsv/vn/hocbong",
        "doc_type": "hoc_bong",
        "title": "Học bổng Khuyến khích Học tập",
        "priority": 2,
        "crawl_interval_days": 14,
    },

    # ── Đào tạo & Chương trình học ───────────────────────────
    {
        "url": "https://hvnh.edu.vn/pdt/vn/CTDT",
        "doc_type": "dao_tao",
        "title": "Chương trình đào tạo các ngành",
        "priority": 2,
        "crawl_interval_days": 30,
    },
    {
        "url": "https://hvnh.edu.vn/vi/dao-tao/lich-hoc-thi",
        "doc_type": "lich_hoc_thi",
        "title": "Lịch học - Lịch thi",
        "priority": 1,
        "crawl_interval_days": 7,
    },

    # ── Tuyển sinh ───────────────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/hvnh/vi/thong-tin-tuyen-sinh",
        "doc_type": "tuyen_sinh",
        "title": "Tuyển sinh Đại học chính quy",
        "priority": 2,
        "crawl_interval_days": 14,
    },
    {
        "url": "https://hvnh.edu.vn/hvnh/vi/thong-tin-tuyen-sinh/thong-bao-tuyen-sinh-sau-dai-hoc-nam-2025-dot-2-3029.html",
        "doc_type": "tuyen_sinh",
        "title": "Tuyển sinh sau Đại học",
        "priority": 2,
        "crawl_interval_days": 14,
    },
    {
        "url": "https://hvnh.edu.vn/clc/vi/home.html",
        "doc_type": "tuyen_sinh",
        "title": "Tuyển sinh CLC",
        "priority": 2,
        "crawl_interval_days": 30,
    },
    {
        "url": "https://hvnh.edu.vn/pdt/vn/ltcddh",
        "doc_type": "tuyen_sinh",
        "title": "Tuyển sinh LTCDDH",
        "priority": 1,
        "crawl_interval_days": 30,
    },
      {
        "url": "https://hvnh.edu.vn/pdt/vn/ctk",
        "doc_type": "tuyen_sinh",
        "title": "Tuyển sinh CTK",
        "priority": 1,
        "crawl_interval_days": 30,
    },

    # ── Sinh viên - Thủ tục hành chính ──────────────────────
    {
        "url": "https://hvnh.edu.vn/pdt/vn/VBBM/Mau-van-ban-bieu-mau-291.html",
        "doc_type": "thu_tuc",
        "title": "Mẫu văn bản - biểu mẫu",
        "priority": 2,
        "crawl_interval_days": 30,
    },
    {
        "url": "https://hvnh.edu.vn/pdt/vn/qtqldt",
        "doc_type": "thu_tuc",
        "title": "Quy trình quản lý đào tạo",
        "priority": 2,
        "crawl_interval_days": 30,
    },

    # ── Đội ngũ cán bộ ──────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/pdt/vn/CB/Doi-ngu-can-bo-254.html",
        "doc_type": "doi_ngu_can_bo",
        "title": "Đội ngũ cán bộ",
        "priority": 3,
        "crawl_interval_days": 14,
    },
     {
        "url": "https://hvnh.edu.vn/pdt/vn/cnnv/chuc-nang-nhiem-vu-284.html",
        "doc_type": "doi_ngu_can_bo",
        "title": "Chức năng nhiệm vụ và quyền hạn của PĐT",
        "priority": 3,
        "crawl_interval_days": 14,
    },
    # ── Nghiên cứu khoa học ──────────────────────────────────
    {
        "url": "https://hvnh.edu.vn/hvnh/vi/ban-tin-nghien-cuu-khoa-hoc",
        "doc_type": "nghien_cuu_khoa_hoc",
        "title": "Bản tin nghiên cứu khoa học",
        "priority": 3,
        "crawl_interval_days": 14,
    },
    {
        "url": "https://hvnh.edu.vn/hvnh/vi/hd-nckh-sinhvien",
        "doc_type": "nghien_cuu_khoa_hoc",
        "title": "Hoạt động NCKH sinh viên",
        "priority": 3,
        "crawl_interval_days": 14,
    },
    {
        "url": "https://hvnh.edu.vn/hvnh/vi/kq-nckh-sinhvien",
        "doc_type": "nghien_cuu_khoa_hoc",
        "title": "Kết quả NCKH sinh viên",
        "priority": 3,
        "crawl_interval_days": 14,
    },
]

# ───────────────────────────────────────────────────────────────
# HELPERS
# ───────────────────────────────────────────────────────────────
def get_urls_by_type(doc_type: str) -> list[dict]:
    """Lấy tất cả URLs theo doc_type."""
    return [u for u in HVNH_CRAWL_URLS if u["doc_type"] == doc_type]


def get_urls_by_priority(priority: int) -> list[dict]:
    """Lấy URLs theo mức độ ưu tiên crawl."""
    return [u for u in HVNH_CRAWL_URLS if u["priority"] == priority]


def get_daily_crawl_urls() -> list[dict]:
    """URLs cần crawl hàng ngày (crawl_interval_days == 1)."""
    return [u for u in HVNH_CRAWL_URLS if u["crawl_interval_days"] == 1]


def all_urls() -> list[str]:
    """Trả về list tất cả URLs (plain string)."""
    return [u["url"] for u in HVNH_CRAWL_URLS]


# Metadata map: doc_type → ChromaDB where filter
DOC_TYPE_TO_FILTER = {
    "thong_bao":   {"doc_type": "thong_bao"},
    "quy_che":     {"doc_type": "quy_che"},
    "hoc_bong":    {"doc_type": "hoc_bong"},
    "dao_tao":     {"doc_type": "dao_tao"},
    "tuyen_sinh":  {"doc_type": "tuyen_sinh"},
    "thu_tuc":     {"doc_type": "thu_tuc"},
    "ren_luyen":   {"doc_type": "ren_luyen"},
    "nghien_cuu":  {"doc_type": "nghien_cuu"},
    "event":       {"doc_type": "event"},
    "su_kien":     {"doc_type": "event"},
}
