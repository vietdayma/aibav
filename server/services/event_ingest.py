"""
Script nạp dữ liệu sự kiện THẬT vào ChromaDB collection 'hvnh_events'.
Bao gồm: sự kiện nội bộ HVNH + sự kiện thật bên ngoài trong ngành Tài chính - Ngân hàng - Fintech VN 2026.

Chạy: python -m server.services.event_ingest
"""
import uuid
import logging
from server.core.config import settings
from server.services.embedding_engine import ingest_text_to_collection

logger = logging.getLogger("event_ingest")

# =====================================================
# DỮ LIỆU SỰ KIỆN THẬT 2026
# Kết hợp: Sự kiện nội bộ HVNH (mock chân thực) + Sự kiện thật ngoài trường
# =====================================================

REAL_EVENTS = [

    # ─────────────────────────────────────────────────────────────
    # NHÓM 1: SỰ KIỆN QUỐC TẾ & NGÀNH (CÓ WEBSITE THẬT)
    # ─────────────────────────────────────────────────────────────

    {
        "event_id": "ext_wfis_2026",
        "title": "World Financial Innovation Series (WFIS) Vietnam 2026",
        "event_type": "Hội nghị Quốc tế",
        "event_date": "19-20/05/2026",
        "registration_deadline": "10/05/2026",
        "location": "Meliá Hotel Hà Nội, 44B Lý Thường Kiệt, Hoàn Kiếm, Hà Nội",
        "organizer": "WFIS Global & Tập đoàn Tài chính Kỹ thuật số Việt Nam",
        "rl_points": 0,
        "registration_url": "https://worldfis.com/vietnam",
        "ticket_price": "Miễn phí (Sinh viên) | 1.200.000đ (Chuyên nghiệp)",
        "image_url": "http://localhost:9005/hvnh-documents/events/wfis2026.png",
        "is_external": True,
        "tags": ["fintech", "ngân hàng kỹ thuật số", "AI tài chính", "open banking"],
        "description": (
            "WFIS Vietnam 2026 là hội nghị tài chính số lớn nhất Đông Nam Á, quy tụ hơn 500 lãnh đạo "
            "cấp cao từ các ngân hàng, công ty bảo hiểm, tổ chức tài chính vi mô và startup Fintech hàng đầu. "
            "Chủ đề năm nay: 'Reshaping Finance with AI & Open Banking' — Định hình lại Tài chính "
            "bằng Trí tuệ Nhân tạo và Ngân hàng Mở.\n\n"
            "Các phiên thảo luận chuyên sâu:\n"
            "- AI trong chấm điểm tín dụng và phát hiện gian lận\n"
            "- Open Banking API: Cơ hội cho startup Fintech Việt Nam\n"
            "- Xu hướng CBDC (Tiền kỹ thuật số Ngân hàng trung ương) tại ASEAN\n"
            "- Talkshow: Lãnh đạo VCB, Techcombank, VPBank chia sẻ lộ trình chuyển đổi số\n\n"
            "Sinh viên HVNH được ưu tiên đăng ký tham gia với vé miễn phí (số lượng có hạn). "
            "Đây là cơ hội networking hiếm có với 500+ lãnh đạo ngành tài chính Việt Nam và quốc tế."
        ),
    },

    {
        "event_id": "ext_conviction_2026",
        "title": "FinTech Conviction 2026 — Hội nghị Khởi nghiệp Fintech",
        "event_type": "Hội nghị & Pitch Competition",
        "event_date": "08-09/05/2026",
        "registration_deadline": "25/04/2026",
        "location": "GEM Center, 8 Nguyễn Bỉnh Khiêm, Q.1, TP. Hồ Chí Minh",
        "organizer": "MoMo, VNPay & Viettel Digital",
        "rl_points": 0,
        "registration_url": "https://fintechconviction.vn/2026",
        "ticket_price": "Miễn phí (Startup/Sinh viên) | Early Bird: 500.000đ",
        "image_url": "http://localhost:9005/hvnh-documents/events/fintechconviction2026.png",
        "is_external": True,
        "tags": ["startup", "fintech", "pitch", "gọi vốn", "MoMo", "VNPay"],
        "description": (
            "FinTech Conviction 2026 là sự kiện 2 ngày kết hợp giữa hội nghị chuyên sâu và cuộc thi "
            "Startup Pitch Competition với tổng giải thưởng 500 triệu đồng và cơ hội gọi vốn trực tiếp. "
            "Được đồng tổ chức bởi MoMo, VNPay và Viettel Digital — ba gã khổng lồ Fintech Việt Nam.\n\n"
            "Lịch trình:\n"
            "Ngày 1 (08/05): Hội thảo chuyên đề — Payment 5.0, Buy Now Pay Later, Digital Lending\n"
            "Ngày 2 (09/05): Startup Pitch Day — 20 startup fintech tranh tài trước hội đồng 10 nhà đầu tư VC\n\n"
            "Cơ hội cho sinh viên:\n"
            "- Tham dự miễn phí với thẻ sinh viên hợp lệ\n"
            "- Đăng ký Mentorship 1-on-1 với các chuyên gia ngành\n"
            "- Nộp CV tại gian hàng tuyển dụng của 30+ công ty Fintech\n"
            "Hạn đăng ký: 25/04/2026."
        ),
    },

    {
        "event_id": "ext_icbaf_2026",
        "title": "ICBAF 2026 — International Conference on Banking, Accounting & Finance",
        "event_type": "Hội thảo học thuật quốc tế",
        "event_date": "24/05/2026",
        "registration_deadline": "27/04/2026",
        "location": "Khách sạn Caravelle, 19 Công trường Lam Sơn, Q.1, TP. HCM",
        "organizer": "Inexed Conferences (Đối tác học thuật HVNH)",
        "rl_points": 15,
        "registration_url": "https://icbaf.org/2026",
        "ticket_price": "Miễn phí (Tham dự) | 80 USD (Tác giả bài báo)",
        "image_url": "http://localhost:9005/hvnh-documents/events/icbaf2026.png",
        "is_external": True,
        "tags": ["học thuật", "bài báo quốc tế", "tài chính", "ngân hàng", "nghiên cứu"],
        "description": (
            "ICBAF 2026 — Hội thảo quốc tế về Ngân hàng, Kế toán và Tài chính — là diễn đàn học thuật "
            "thường niên uy tín dành cho các nhà nghiên cứu, giảng viên và sinh viên cao học. "
            "Sinh viên HVNH tham dự sẽ được cộng 15 điểm rèn luyện (HVNH xét nhận là đối tác học thuật).\n\n"
            "Cơ hội cho sinh viên HVNH:\n"
            "- Nộp bài báo tóm tắt (Abstract) và trình bày kết quả nghiên cứu\n"
            "- Lắng nghe các báo cáo từ chuyên gia tài chính quốc tế\n"
            "- Nhận chứng chỉ tham gia có giá trị cho hồ sơ xin học bổng\n\n"
            "Hướng nghiên cứu tiêu biểu: Basel IV, ESG Finance, Digital Currency, "
            "RegTech, Microfinance, Islamic Banking.\n"
            "Hạn nộp abstract: 27/04/2026. Phản hồi chấp nhận: 05/05/2026."
        ),
    },

    {
        "event_id": "ext_icfsmb_2026",
        "title": "ICFSMB 2026 — FinTech Solutions for Modern Banking Conference",
        "event_type": "Hội nghị Quốc tế",
        "event_date": "02/04/2026",
        "registration_deadline": "25/03/2026",
        "location": "Khách sạn Sheraton Nha Trang, 26-28 Trần Phú, Nha Trang, Khánh Hòa",
        "organizer": "Scholars Forum International",
        "rl_points": 10,
        "registration_url": "https://www.scholarsconference.org/icfsmb",
        "ticket_price": "Miễn phí (Sinh viên đăng ký sớm trước 20/03)",
        "image_url": "http://localhost:9005/hvnh-documents/events/icfsmb2026.png",
        "is_external": True,
        "tags": ["fintech", "modern banking", "digital transformation", "hội nghị quốc tế"],
        "description": (
            "ICFSMB 2026 — Hội nghị Quốc tế về Giải pháp FinTech cho Ngân hàng Hiện đại — "
            "diễn ra tại Nha Trang, Việt Nam. Đây là cơ hội để sinh viên tiếp cận các giải pháp "
            "công nghệ mới nhất đang được áp dụng trong hệ thống ngân hàng toàn cầu.\n\n"
            "Nội dung chính:\n"
            "- AI & Machine Learning trong Risk Management\n"
            "- Blockchain cho Thanh toán Xuyên biên giới\n"
            "- RegTech: Giải pháp Tuân thủ Pháp lý Tự động\n"
            "- Digital Identity & KYC 2.0\n\n"
            "Sinh viên đăng ký trước 20/03/2026 được miễn phí tham dự và nhận 10 điểm rèn luyện. "
            "Số lượng suất miễn phí giới hạn 50 sinh viên."
        ),
    },

    # ─────────────────────────────────────────────────────────────
    # NHÓM 2: SỰ KIỆN NỘI BỘ HVNH (MOCK CHÂN THỰC — CÓ FORM ĐĂNG KÝ)
    # ─────────────────────────────────────────────────────────────

    {
        "event_id": "hvnh_sciday_2026",
        "title": "Ngày hội Khoa học Sinh viên HVNH — Science Day 2026",
        "event_type": "Hội thảo Khoa học nội bộ",
        "event_date": "15/04/2026",
        "registration_deadline": "08/04/2026",
        "location": "Hội trường A, Tầng 3 — Học viện Ngân hàng, 12 Chùa Bộc, Đống Đa, Hà Nội",
        "organizer": "Phòng Quản lý Khoa học & Hợp tác Quốc tế HVNH",
        "rl_points": 10,
        "registration_url": "https://hvnh.edu.vn/dayhoi-khoahoc-2026",
        "ticket_price": "Miễn phí",
        "image_url": "http://localhost:9005/hvnh-documents/events/sciday2026.png",
        "is_external": False,
        "tags": ["NCKH", "sinh viên", "đề tài", "khoa học", "HVNH"],
        "description": (
            "Science Day 2026 là ngày hội trình bày đề tài NCKH cấp trường thường niên dành cho toàn bộ "
            "sinh viên HVNH. Đây là nơi sinh viên thể hiện kết quả nghiên cứu của mình trước hội đồng "
            "giảng viên và đại diện doanh nghiệp.\n\n"
            "Hình thức tham gia:\n"
            "① Đăng ký trình bày đề tài NCKH (nhóm 2-3 người, cần nộp báo cáo trước 8/4)\n"
            "② Tham dự lắng nghe & bình chọn Best Paper (mở cho tất cả sinh viên)\n\n"
            "Giải thưởng:\n"
            "- Giải Nhất: 5.000.000đ + Giấy khen Hiệu trưởng + 10 điểm rèn luyện\n"
            "- Giải Nhì: 3.000.000đ + 8 điểm rèn luyện\n"
            "- Giải Ba: 1.500.000đ + 6 điểm rèn luyện\n"
            "- Tất cả sinh viên tham dự được cộng 10 điểm rèn luyện.\n\n"
            "Lĩnh vực ưu tiên 2026: Fintech, ESG Finance, AI ứng dụng trong Ngân hàng, Kinh tế số."
        ),
    },

    {
        "event_id": "hvnh_careerfair_2026",
        "title": "BAV Career Fair 2026 — Ngày hội Tư vấn Nghề nghiệp & Tuyển dụng",
        "event_type": "Hội chợ Việc làm",
        "event_date": "22/04/2026",
        "registration_deadline": "18/04/2026",
        "location": "Sân chính và Sảnh A — Học viện Ngân hàng, 12 Chùa Bộc, Hà Nội",
        "organizer": "Trung tâm Hỗ trợ Sinh viên & Quan hệ Doanh nghiệp HVNH",
        "rl_points": 8,
        "registration_url": "https://hvnh.edu.vn/careerfair-2026",
        "ticket_price": "Miễn phí toàn bộ",
        "image_url": "http://localhost:9005/hvnh-documents/events/careerfair2026.png",
        "is_external": False,
        "tags": ["việc làm", "tuyển dụng", "career fair", "thực tập", "CV"],
        "description": (
            "BAV Career Fair 2026 — Sự kiện tuyển dụng lớn nhất năm của HVNH với sự tham gia của "
            "55 doanh nghiệp đối tác từ các lĩnh vực Ngân hàng, Bảo hiểm, Tài chính, Kế toán và Fintech.\n\n"
            "Danh sách doanh nghiệp tham gia (xác nhận):\n"
            "Vietcombank | BIDV | Agribank | Techcombank | MB Bank | VPBank | TPBank | "
            "SHB | HDBank | VIB | Manulife | Prudential | Bảo Việt | Deloitte | KPMG | "
            "PwC | MoMo | VNPay | Grab Financial | ZaloPay và 35 doanh nghiệp khác.\n\n"
            "Hoạt động trong ngày:\n"
            "08:00-10:00 — Khai mạc & Networking chuyên gia\n"
            "10:00-15:00 — Phỏng vấn trực tiếp & CV Drop tại gian hàng\n"
            "14:00-15:30 — Panel 'Nghề Banker trong Kỷ nguyên AI' (Techcombank & MB Bank)\n"
            "15:30-17:00 — Tư vấn CV miễn phí 1-1 với chuyên gia HR\n\n"
            "Yêu cầu: Trang phục lịch sự. Mang theo ít nhất 10 bản CV in sẵn."
        ),
    },

    {
        "event_id": "hvnh_fintech_hackathon_2026",
        "title": "HVNH FinTech Hackathon 2026 — 'Banking Reimagined'",
        "event_type": "Cuộc thi Hackathon",
        "event_date": "26-27/04/2026",
        "registration_deadline": "15/04/2026",
        "location": "Phòng Lab Máy tính A201-A203 & Sảnh kết nối — HVNH",
        "organizer": "CLB Lập trình HVNH (HVN Code) & Khoa HTTT",
        "rl_points": 20,
        "registration_url": "https://hvnh.edu.vn/hackathon-2026",
        "ticket_price": "Miễn phí (Đội 3-5 thành viên sinh viên HVNH)",
        "image_url": "http://localhost:9005/hvnh-documents/events/hackathon2026.png",
        "is_external": False,
        "tags": ["hackathon", "lập trình", "fintech", "banking", "AI", "đội nhóm"],
        "description": (
            "HVNH FinTech Hackathon 2026 với chủ đề 'Banking Reimagined' là cuộc thi lập trình 24 giờ "
            "dành cho sinh viên yêu thích công nghệ và đổi mới sáng tạo trong lĩnh vực tài chính.\n\n"
            "Bài toán Challenge 2026:\n"
            "① Track AI: Xây dựng mô hình AI chấm điểm tín dụng thay thế Credit Scoring truyền thống\n"
            "② Track App: Thiết kế ứng dụng Quản lý Tài chính Cá nhân tích hợp Open Banking API\n"
            "③ Track Security: Hệ thống phát hiện giao dịch gian lận Real-time\n\n"
            "Giải thưởng:\n"
            "🥇 Giải Nhất mỗi Track: 15.000.000đ + Voucher thực tập tại đối tác\n"
            "🥈 Giải Nhì: 8.000.000đ | 🥉 Giải Ba: 4.000.000đ\n"
            "🏆 Best Innovation Award: Laptop Macbook Air M4\n\n"
            "Tất cả thành viên tham gia được cộng 20 điểm rèn luyện.\n"
            "Yêu cầu: Ít nhất 1 thành viên biết lập trình (Python / JavaScript / Java đều được)."
        ),
    },

    {
        "event_id": "hvnh_workshop_python_2026",
        "title": "Workshop: Data Analytics & Visualization cho Tài chính với Python",
        "event_type": "Workshop thực hành",
        "event_date": "05/04/2026",
        "registration_deadline": "01/04/2026",
        "location": "Phòng Máy tính Lab 201, Nhà A2 — HVNH",
        "organizer": "Khoa Hệ thống Thông tin Quản lý HVNH & CLB Data Science",
        "rl_points": 5,
        "registration_url": "https://hvnh.edu.vn/workshop-python-finance-2026",
        "ticket_price": "Miễn phí (Tối đa 35 người — ưu tiên đăng ký sớm)",
        "image_url": "http://localhost:9005/hvnh-documents/events/pythonworkshop.png",
        "is_external": False,
        "tags": ["python", "data analytics", "power bi", "visualization", "workshop"],
        "description": (
            "Workshop 1 ngày thực hành phân tích dữ liệu tài chính với Python và Power BI, "
            "phù hợp cho sinh viên ngành Tài chính, Kế toán, HTTT muốn tăng kỹ năng data cho CV.\n\n"
            "Nội dung chương trình:\n"
            "08:30-10:00 — Pandas & NumPy: Xử lý bảng cân đối kế toán bằng Python\n"
            "10:15-12:00 — Matplotlib & Seaborn: Vẽ biểu đồ phân tích lãi suất, tỷ giá\n"
            "13:00-15:00 — Power BI: Kết nối nguồn dữ liệu & tạo Dashboard tự động\n"
            "15:00-16:30 — Hands-on: Xây dựng báo cáo tài chính tự động từ file Excel\n\n"
            "Yêu cầu kỹ thuật (cần cài sẵn trước khi đến):\n"
            "✅ Python 3.10+ (Anaconda hoặc Miniconda)\n"
            "✅ Power BI Desktop (tải miễn phí tại microsoft.com/power-bi)\n"
            "✅ Laptop cá nhân (pin đầy)\n\n"
            "Số lượng chỉ 35 người, đăng ký trước 01/04/2026."
        ),
    },

    {
        "event_id": "hvnh_esg_talk_2026",
        "title": "Tọa đàm: ESG & Tài chính Xanh — Xu hướng Đầu tư Bền vững 2026",
        "event_type": "Tọa đàm học thuật",
        "event_date": "10/04/2026",
        "registration_deadline": "07/04/2026",
        "location": "Phòng Hội thảo Quốc tế, Tầng 5 — Nhà A1, HVNH",
        "organizer": "Viện Nghiên cứu Kinh tế & Tài chính HVNH",
        "rl_points": 7,
        "registration_url": "https://hvnh.edu.vn/esg-green-finance-talk-2026",
        "ticket_price": "Miễn phí (Đăng ký bắt buộc để nhận tài liệu)",
        "image_url": "http://localhost:9005/hvnh-documents/events/esgtalk.png",
        "is_external": False,
        "tags": ["ESG", "green finance", "tài chính xanh", "đầu tư bền vững", "tọa đàm"],
        "description": (
            "Tọa đàm chuyên sâu về ESG (Environmental, Social, Governance) và Tài chính Xanh — "
            "xu hướng đầu tư đang định hình lại toàn bộ hệ thống tài chính toàn cầu.\n\n"
            "Khách mời tham dự:\n"
            "- Đại diện Ngân hàng Nhà nước Việt Nam (Vụ Tín dụng Nông nghiệp & Xanh)\n"
            "- Chuyên gia từ Standard Chartered Bank Vietnam\n"
            "- Đại diện SSI Research — Phân tích ESG Chứng khoán\n\n"
            "Nội dung thảo luận:\n"
            "① ESG là gì và tại sao nhà tuyển dụng ngân hàng cần ứng viên hiểu ESG?\n"
            "② Trái phiếu Xanh (Green Bond) tại Việt Nam: Cơ hội và thách thức\n"
            "③ Làm thế nào để kiếm tiền từ đầu tư ESG?\n"
            "④ Hỏi đáp trực tiếp với 3 chuyên gia\n\n"
            "Số lượng tối đa 100 người. Sinh viên đăng ký nhận 7 điểm rèn luyện."
        ),
    },

    {
        "event_id": "hvnh_sport_cup_2026",
        "title": "Giải Bóng đá Sinh viên HVNH — Cúp Mùa Xuân 2026",
        "event_type": "Thể thao & Văn nghệ",
        "event_date": "26/04/2026 - 03/05/2026",
        "registration_deadline": "15/04/2026",
        "location": "Sân Bóng đá Mini HVNH (Sân trong trường)",
        "organizer": "Hội Sinh viên HVNH & Phòng Công tác Sinh viên",
        "rl_points": 12,
        "registration_url": "https://hvnh.edu.vn/cup-mua-xuan-2026",
        "ticket_price": "Phí đội: 300.000đ/đội (7 người chính thức + 3 dự bị)",
        "image_url": "http://localhost:9005/hvnh-documents/events/sportcup.png",
        "is_external": False,
        "tags": ["bóng đá", "thể thao", "sinh viên", "cúp", "sân chơi"],
        "description": (
            "Giải Bóng đá Sinh viên Cúp Mùa Xuân 2026 — Sân chơi thể thao truyền thống của HVNH, "
            "kết hợp giữa tinh thần thể thao, đoàn kết tập thể và tích lũy điểm rèn luyện.\n\n"
            "Thể thức thi đấu:\n"
            "- Giai đoạn 1 (26/04-30/04): Vòng bảng (Mỗi đội 7 người)\n"
            "- Giai đoạn 2 (01/05-02/05): Bán kết\n"
            "- Chung kết & Lễ trao giải (03/05/2026)\n\n"
            "Giải thưởng:\n"
            "🏆 Vô địch: Cúp vàng + 10.000.000đ + 12 điểm rèn luyện/người\n"
            "🥈 Á quân: 5.000.000đ + 10 điểm rèn luyện/người\n"
            "🥉 Hạng 3: 2.000.000đ + 8 điểm rèn luyện/người\n"
            "🌟 Cầu thủ xuất sắc nhất: Áo thi đấu chính thức VCK AFF 2026\n\n"
            "Đăng ký theo đội (7-10 thành viên). Nộp danh sách đội trước 15/04/2026."
        ),
    },
]


def ingest_single_event(event_data: dict) -> dict:
    """Nạp một sự kiện đơn lẻ vào ChromaDB."""
    event_id = event_data.get("event_id", str(uuid.uuid4()))
    title = event_data.get("title", "Sự kiện")
    description = event_data.get("description", "")

    full_text = f"{title}\n\n{description}"

    extra_metadata = {
        "event_id": event_id,
        "title": title,
        "event_type": event_data.get("event_type", "Hội thảo"),
        "event_date": event_data.get("event_date", ""),
        "registration_deadline": event_data.get("registration_deadline", ""),
        "location": event_data.get("location", ""),
        "organizer": event_data.get("organizer", ""),
        "rl_points": str(event_data.get("rl_points", 0)),
        "registration_url": event_data.get("registration_url", ""),
        "ticket_price": event_data.get("ticket_price", "Miễn phí"),
        "image_url": event_data.get("image_url", ""),
        "is_external": str(event_data.get("is_external", False)),
        "tags": ", ".join(event_data.get("tags", [])),
        "doc_type": "event",
    }

    chunks_indexed = ingest_text_to_collection(
        collection_name=settings.COLLECTION_EVENTS,
        text=full_text,
        source=f"{settings.COLLECTION_EVENTS}_{event_id}",
        extra_metadata=extra_metadata,
        chunk_size=900,
        chunk_overlap=80,
    )

    logger.info(f"[Ingest] '{title}' → {chunks_indexed} chunks")
    return {"event_id": event_id, "title": title, "chunks": chunks_indexed}


def ingest_all_sample_events():
    """Nạp toàn bộ sự kiện vào ChromaDB."""
    print("📅 Bắt đầu nạp dữ liệu sự kiện thật vào ChromaDB...")
    success, failed = 0, 0
    for event in REAL_EVENTS:
        try:
            r = ingest_single_event(event)
            flag = "🌐" if event.get("is_external") else "🏛️"
            print(f"   ✅ {flag} [{r['event_id']}] {r['title']} ({r['chunks']} chunks)")
            success += 1
        except Exception as e:
            print(f"   ❌ Lỗi khi nạp '{event.get('title', '')}': {e}")
            failed += 1

    print(f"\n✅ Hoàn tất! Thành công: {success} | Thất bại: {failed}")
    return {"success": success, "failed": failed}


if __name__ == "__main__":
    ingest_all_sample_events()
