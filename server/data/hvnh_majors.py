"""
HVNH Majors Data — Tất cả ngành học hệ chuẩn của Học viện Ngân hàng.
Cập nhật từ bảng tuyển sinh 2024–2025.

Dùng để:
  1. Seed ChromaDB collection `hvnh_majors` (context cho Major Advisor Agent)
  2. Map mã ngành ↔ tên ngành trong các agent
  3. Gợi ý jobs theo ngành
"""

HVNH_MAJORS = {
    # ── Kế toán – Kiểm toán ──────────────────────────────────────
    "ACT02": {
        "name": "Kế toán",
        "code": "ACT02",
        "quota": 60,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Kế toán viên tại ngân hàng, doanh nghiệp, kiểm toán",
            "Kiểm soát nội bộ tài chính",
            "Trưởng phòng kế toán",
            "Chuyên viên thuế, tài chính doanh nghiệp",
        ],
        "related_jobs": ["kế toán", "kiểm toán", "tài chính", "thuế"],
    },
    "ACT04": {
        "name": "Kiểm toán",
        "code": "ACT04",
        "quota": 120,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Kiểm toán viên tại Big4 (Deloitte, PwC, KPMG, EY)",
            "Kiểm toán nội bộ tại ngân hàng, tập đoàn lớn",
            "Chuyên viên kiểm soát rủi ro",
        ],
        "related_jobs": ["kiểm toán", "audit", "kế toán", "tài chính"],
    },

    # ── Ngân hàng ──────────────────────────────────────────────────
    "BANK02": {
        "name": "Ngân hàng",
        "code": "BANK02",
        "quota": 130,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Chuyên viên tín dụng, thanh toán quốc tế",
            "Giao dịch viên ngân hàng",
            "Kiểm soát viên rủi ro tín dụng",
            "Quản lý quan hệ khách hàng doanh nghiệp / cá nhân",
        ],
        "related_jobs": ["ngân hàng", "tín dụng", "thanh toán", "giao dịch viên"],
    },
    "BANK03": {
        "name": "Ngân hàng số",
        "code": "BANK03",
        "quota": 60,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Chuyên viên ngân hàng số, Fintech",
            "Phát triển sản phẩm số tại ngân hàng",
            "Phân tích dữ liệu khách hàng ngân hàng",
        ],
        "related_jobs": ["ngân hàng số", "fintech", "digital banking"],
    },

    # ── Quản trị kinh doanh ────────────────────────────────────────
    "BUS02": {
        "name": "Quản trị kinh doanh",
        "code": "BUS02",
        "quota": 60,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Quản trị dự án, điều hành doanh nghiệp",
            "Chuyên viên kinh doanh, phát triển thị trường",
            "Quản lý sản phẩm / dịch vụ",
        ],
        "related_jobs": ["quản trị kinh doanh", "kinh doanh", "business development"],
    },
    "BUS03": {
        "name": "Quản trị du lịch",
        "code": "BUS03",
        "quota": 50,
        "subject_groups": ["A01", "D01", "D07", "D09"],
        "career_paths": [
            "Quản lý khách sạn, resort",
            "Điều hành tour, quản lý điểm đến",
            "Marketing du lịch",
        ],
        "related_jobs": ["du lịch", "hospitality", "quản lý khách sạn", "tour"],
    },
    "BUS07": {
        "name": "Marketing",
        "code": "BUS07",
        "quota": 50,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Chuyên viên Marketing tại ngân hàng, Fintech",
            "Digital Marketing, Social Media Manager",
            "Brand Manager, Product Marketing",
        ],
        "related_jobs": ["marketing", "digital marketing", "branding", "quảng cáo"],
    },

    # ── Khoa học dữ liệu ───────────────────────────────────────────
    "DS01": {
        "name": "Khoa học dữ liệu trong kinh tế và kinh doanh",
        "code": "DS01",
        "quota": 50,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Data Scientist tại ngân hàng, Fintech",
            "Data Analyst — phân tích rủi ro, tín dụng",
            "Business Intelligence / AI Engineer",
        ],
        "related_jobs": ["data science", "data analyst", "AI", "machine learning", "python"],
    },

    # ── Kinh tế ────────────────────────────────────────────────────
    "ECON01": {
        "name": "Kinh tế đầu tư",
        "code": "ECON01",
        "quota": 60,
        "subject_groups": ["A01", "D01", "D07", "D09"],
        "career_paths": [
            "Chuyên viên phân tích đầu tư chứng khoán",
            "Quản lý danh mục đầu tư (fund manager)",
            "Chuyên viên M&A, tư vấn đầu tư",
        ],
        "related_jobs": ["đầu tư", "chứng khoán", "investment", "phân tích tài chính"],
    },

    # ── Tài chính ─────────────────────────────────────────────────
    "FIN02": {
        "name": "Tài chính",
        "code": "FIN02",
        "quota": 100,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Chuyên viên tài chính doanh nghiệp",
            "Phân tích tài chính, định giá",
            "Quản lý rủi ro tài chính",
            "Chuyên viên bảo hiểm",
        ],
        "related_jobs": ["tài chính", "finance", "phân tích tài chính", "bảo hiểm"],
    },
    "FIN03": {
        "name": "Công nghệ tài chính",
        "code": "FIN03",
        "quota": 60,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Lập trình viên Fintech, Core Banking",
            "Phát triển sản phẩm tài chính số",
            "Chuyên viên bảo mật hệ thống tài chính",
        ],
        "related_jobs": ["fintech", "công nghệ tài chính", "lập trình", "blockchain"],
    },

    # ── Ngoại ngữ ─────────────────────────────────────────────────
    "FL01": {
        "name": "Ngôn ngữ Anh Tài Chính - Ngân hàng",
        "code": "FL01",
        "quota": 100,
        "subject_groups": ["A01", "D01", "D07", "D09"],
        "career_paths": [
            "Chuyên viên quan hệ quốc tế tại ngân hàng",
            "Phiên dịch tài chính, ngân hàng",
            "Giao dịch quốc tế, thanh toán quốc tế",
        ],
        "related_jobs": ["tiếng anh", "phiên dịch", "quan hệ quốc tế", "ngân hàng quốc tế"],
    },

    # ── Kinh doanh quốc tế ────────────────────────────────────────
    "IB01": {
        "name": "Kinh doanh quốc tế",
        "code": "IB01",
        "quota": 120,
        "subject_groups": ["A01", "D01", "D07", "D09"],
        "career_paths": [
            "Chuyên viên xuất nhập khẩu",
            "Kinh doanh tại các công ty đa quốc gia",
            "Tư vấn thương mại quốc tế",
        ],
        "related_jobs": ["xuất nhập khẩu", "kinh doanh quốc tế", "thương mại", "FDI"],
    },
    "IB02": {
        "name": "Logistics và quản lý chuỗi cung ứng",
        "code": "IB02",
        "quota": 70,
        "subject_groups": ["A01", "D01", "D07", "D09"],
        "career_paths": [
            "Chuyên viên logistics, vận chuyển hàng hóa",
            "Quản lý chuỗi cung ứng tại tập đoàn lớn",
            "Điều phối kho bãi, xuất nhập khẩu",
        ],
        "related_jobs": ["logistics", "supply chain", "vận chuyển", "kho bãi"],
    },

    # ── CNTT ──────────────────────────────────────────────────────
    "IT01": {
        "name": "Công nghệ thông tin",
        "code": "IT01",
        "quota": 100,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Lập trình viên (Backend/Frontend/Mobile)",
            "DevOps, Cloud Engineer tại ngân hàng",
            "Phân tích hệ thống, BA",
            "An ninh mạng, Cybersecurity",
            "IT Helpdesk",
            "IT Support", "Quản trị hệ thống",
            "Quản trị mạng", "Kỹ sư phần mềm",
            "Kỹ sư AI"
        ],
        "related_jobs": ["lập trình", "IT", "software engineer", "devops", "cloud", "IT Helpdesk", "IT Support", "Quản trị hệ thống", "Quản trị mạng", "Kỹ sư phần mềm", "Kỹ sư AI"],
    },

    # ── Luật ──────────────────────────────────────────────────────
    "LAW01": {
        "name": "Luật kinh tế",
        "code": "LAW01",
        "quota": 250,
        "subject_groups": ["C00", "C03", "D01", "D07"],
        "career_paths": [
            "Luật sư tại ngân hàng, doanh nghiệp",
            "Pháp chế nội bộ, tuân thủ (Compliance)",
            "Tư vấn pháp lý tài chính",
        ],
        "related_jobs": ["luật", "pháp chế", "compliance", "tư vấn pháp lý"],
    },

    # ── Hệ thống thông tin ────────────────────────────────────────
    "MIS01": {
        "name": "Hệ thống thông tin quản lý",
        "code": "MIS01",
        "quota": 70,
        "subject_groups": ["A00", "A01", "D01", "D07"],
        "career_paths": [
            "Phân tích hệ thống thông tin quản lý",
            "Triển khai ERP, CRM tại ngân hàng, doanh nghiệp",
            "Business Analyst, IT Project Manager",
        ],
        "related_jobs": ["hệ thống thông tin", "ERP", "CRM", "business analyst", "project manager"],
    },
}


def get_major_by_code(code: str) -> dict:
    """Lấy thông tin ngành theo mã ngành (case insensitive)."""
    return HVNH_MAJORS.get(code.upper(), {})


def search_major_by_name(keyword: str) -> list[dict]:
    """Tìm ngành theo tên (partial match, tiếng Việt)."""
    keyword_lower = keyword.lower()
    results = []
    for code, info in HVNH_MAJORS.items():
        name_lower = info["name"].lower()
        if keyword_lower in name_lower:
            results.append({"code": code, **info})
    return results


def get_related_jobs_for_major(major_code: str) -> list[str]:
    """Lấy danh sách từ khoá tìm việc phù hợp với ngành."""
    major = HVNH_MAJORS.get(major_code.upper())
    if not major:
        return []
    return major.get("related_jobs", [])


def all_careers_text() -> str:
    """Tổng hợp tất cả ngành thành 1 đoạn văn bản cho embedding."""
    lines = []
    for code, info in HVNH_MAJORS.items():
        lines.append(
            f"Ngành {info['name']} (Mã: {code})\n"
            f"Chỉ tiêu: {info['quota']} | Tổ hợp: {', '.join(info['subject_groups'])}\n"
            f"Điểm chuẩn: {info.get('admission_score_2024') or 'N/A'} (2024)\n"
            f"Cơ hội nghề nghiệp: {'; '.join(info['career_paths'])}\n"
            f"Từ khoá việc làm: {', '.join(info['related_jobs'])}"
        )
    return "\n\n".join(lines)
