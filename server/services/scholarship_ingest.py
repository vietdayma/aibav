"""
Script nạp dữ liệu học bổng THẬT vào ChromaDB collection 'hvnh_scholarships'.
Bao gồm: học bổng nội bộ HVNH + học bổng bên ngoài (quốc tế, chính phủ).

Chạy: python -m server.services.scholarship_ingest

Luồng dữ liệu:
  SAMPLE_SCHOLARSHIPS (list[dict])
    → ingest_single_scholarship()
      → ingest_text_to_collection("hvnh_scholarships", ...)
        → clean → chunk → embed → upsert ChromaDB
"""
import uuid
import logging
from server.core.config import settings
from server.services.embedding_engine import ingest_text_to_collection

logger = logging.getLogger("scholarship_ingest")

# =====================================================
# DỮ LIỆU HỌC BỔNG THẬT 2026
# =====================================================

SAMPLE_SCHOLARSHIPS = [

    # ─────────────────────────────────────────────────
    # NHÓM 1: HỌC BỔNG NỘI BỘ HVNH
    # ─────────────────────────────────────────────────

    {
        "scholarship_id": "sc_hvnh_xuat_sac_2026",
        "title": "Học bổng Sinh viên Xuất sắc HVNH — Học kỳ 2, Năm học 2025-2026",
        "provider": "Học viện Ngân hàng",
        "amount": "5.000.000đ/kỳ",
        "category": "internal",
        "gpa_required": 3.6,
        "deadline": "30/04/2026",
        "requirements": (
            "- GPA ≥ 3.6/4.0 (hoặc tương đương 8.5/10)\n"
            "- Điểm rèn luyện ≥ 85 (Loại Tốt trở lên)\n"
            "- Không có môn thi lại trong học kỳ trước\n"
            "- Ưu tiên sinh viên có hoạt động NCKH hoặc đạt giải các cuộc thi học thuật"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/hvnh_xuatsac.png",
        "description": (
            "Học bổng Sinh viên Xuất sắc là chương trình khen thưởng học thuật thường niên của HVNH, "
            "dành cho những sinh viên có thành tích học tập và rèn luyện vượt trội trong mỗi học kỳ.\n\n"
            "Quy trình xét duyệt:\n"
            "1. Phòng Đào tạo trích xuất danh sách sinh viên đủ điều kiện GPA ≥ 3.6\n"
            "2. Phòng Công tác Sinh viên kiểm tra điểm rèn luyện ≥ 85\n"
            "3. Hội đồng Xét học bổng cấp trường phê duyệt\n"
            "4. Thông báo kết quả trên Portal HVNH trong vòng 2 tuần sau deadline\n\n"
            "Số suất: 50 suất / học kỳ. Giá trị: 5.000.000đ/suất + Giấy khen."
        ),
    },

    {
        "scholarship_id": "sc_hvnh_khuyen_khich_2026",
        "title": "Học bổng Khuyến khích Học tập HVNH — Học kỳ 2, 2025-2026",
        "provider": "Học viện Ngân hàng",
        "amount": "2.500.000đ/kỳ",
        "category": "internal",
        "gpa_required": 3.2,
        "deadline": "30/04/2026",
        "requirements": (
            "- GPA ≥ 3.2/4.0\n"
            "- Điểm rèn luyện ≥ 75 (Loại Khá trở lên)\n"
            "- Không bị kỷ luật trong năm học"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/hvnh_khuyenkhich.png",
        "description": (
            "Học bổng Khuyến khích Học tập dành cho sinh viên có thành tích tốt — "
            "mức GPA từ 3.2 trở lên. Đây là dạng học bổng phổ biến nhất tại HVNH "
            "nhằm khuyến khích sinh viên duy trì phong độ học tập.\n\n"
            "Số suất: 200 suất / học kỳ. Giá trị: 2.500.000đ/suất."
        ),
    },

    {
        "scholarship_id": "sc_hvnh_hoancanhkk_2026",
        "title": "Học bổng Hoàn cảnh Khó khăn HVNH — Năm học 2025-2026",
        "provider": "Quỹ Hỗ trợ Sinh viên HVNH",
        "amount": "3.000.000đ - 10.000.000đ/năm (tùy mức độ)",
        "category": "internal",
        "gpa_required": 2.5,
        "deadline": "15/05/2026",
        "requirements": (
            "- Sinh viên có hoàn cảnh gia đình khó khăn (xác nhận UBND địa phương)\n"
            "- GPA ≥ 2.5 (đảm bảo tiến độ học tập)\n"
            "- Sinh viên mồ côi, gia đình thuộc hộ nghèo/cận nghèo được ưu tiên xét\n"
            "- Nộp hồ sơ gồm: Đơn xin (mẫu HVNH), Xác nhận hộ nghèo, Bảng điểm"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/hvnh_hoancanhkk.png",
        "description": (
            "Quỹ Hỗ trợ Sinh viên HVNH được thành lập năm 2010 với sứ mệnh đồng hành cùng "
            "sinh viên có hoàn cảnh khó khăn nhưng có ý chí vươn lên trong học tập.\n\n"
            "Mức hỗ trợ năm 2026:\n"
            "- Mức 1 (Đặc biệt khó khăn — mồ côi/tàn tật): 10.000.000đ/năm\n"
            "- Mức 2 (Hộ nghèo): 7.000.000đ/năm\n"
            "- Mức 3 (Cận nghèo): 5.000.000đ/năm\n"
            "- Mức 4 (Khó khăn đột xuất — gia đình bệnh nặng, thiên tai): 3.000.000đ/lần\n\n"
            "Nộp hồ sơ tại Phòng Công tác Sinh viên (P.105, Nhà A1, HVNH) trước 15/05/2026."
        ),
    },

    # ─────────────────────────────────────────────────
    # NHÓM 2: HỌC BỔNG BÊN NGOÀI (QUỐC TẾ + CHÍNH PHỦ)
    # ─────────────────────────────────────────────────

    {
        "scholarship_id": "sc_koica_2026",
        "title": "Học bổng KOICA — Chương trình Hợp tác Quốc tế Hàn Quốc 2026",
        "provider": "KOICA (Korea International Cooperation Agency)",
        "amount": "Full Scholarship (Học phí + Sinh hoạt phí + Vé máy bay)",
        "category": "external",
        "gpa_required": 3.0,
        "deadline": "31/05/2026",
        "requirements": (
            "- Quốc tịch Việt Nam\n"
            "- GPA ≥ 3.0/4.0\n"
            "- IELTS ≥ 6.0 hoặc TOPIK ≥ Level 3\n"
            "- Tuổi dưới 40\n"
            "- Chưa từng nhận học bổng toàn phần của Chính phủ Hàn Quốc\n"
            "- Ưu tiên ngành: Kinh tế phát triển, Tài chính công, Quản trị công"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/koica.png",
        "description": (
            "KOICA Scholarship Program (KSP) là chương trình học bổng toàn phần của Chính phủ Hàn Quốc "
            "dành cho công dân các nước đang phát triển, bao gồm Việt Nam.\n\n"
            "Quyền lợi:\n"
            "- Miễn 100% học phí tại các trường ĐH Top Hàn Quốc (SNU, Yonsei, Korea University...)\n"
            "- Sinh hoạt phí: $900 USD/tháng\n"
            "- Vé máy bay khứ hồi Việt Nam — Hàn Quốc\n"
            "- Bảo hiểm y tế + Phụ cấp nghiên cứu\n\n"
            "Thời hạn đào tạo: 2 năm (Thạc sĩ). "
            "Hạn nộp hồ sơ qua hệ thống online KOICA: 31/05/2026.\n\n"
            "Sinh viên HVNH có thể liên hệ Phòng HTQT để được hỗ trợ hồ sơ."
        ),
    },

    {
        "scholarship_id": "sc_mext_2026",
        "title": "Học bổng Chính phủ Nhật Bản (MEXT) — Năm học 2026-2027",
        "provider": "Bộ Giáo dục, Văn hóa, Thể thao, Khoa học và Công nghệ Nhật Bản (MEXT)",
        "amount": "Full Scholarship (¥143,000/tháng + Học phí + Vé máy bay)",
        "category": "external",
        "gpa_required": 3.0,
        "deadline": "20/04/2026",
        "requirements": (
            "- Quốc tịch Việt Nam, sinh sau 02/04/1991\n"
            "- Tốt nghiệp ĐH hoặc sẽ tốt nghiệp trước 09/2026\n"
            "- GPA ≥ 3.0/4.0\n"
            "- IELTS ≥ 5.5 hoặc JLPT ≥ N3\n"
            "- Ngành ưu tiên: Kinh tế, Tài chính, Kỹ thuật, Khoa học Xã hội"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/mext.png",
        "description": (
            "Học bổng MEXT (Monbukagakusho) là một trong những học bổng uy tín nhất châu Á, "
            "do Chính phủ Nhật Bản cấp hàng năm cho sinh viên quốc tế.\n\n"
            "Quyền lợi:\n"
            "- Sinh hoạt phí: ¥143,000/tháng (~25 triệu VND)\n"
            "- Miễn 100% học phí tại ĐH Nhật Bản\n"
            "- Vé máy bay khứ hồi\n"
            "- Khóa học tiếng Nhật miễn phí 6 tháng trước nhập học\n\n"
            "Chỉ tiêu Việt Nam 2026: ~120 suất (Thạc sĩ + Tiến sĩ).\n"
            "Nộp hồ sơ qua Đại sứ quán Nhật Bản tại Hà Nội trước 20/04/2026."
        ),
    },

    {
        "scholarship_id": "sc_vietcombank_2026",
        "title": "Học bổng Vietcombank — 'Chắp cánh Ước mơ' 2026",
        "provider": "Ngân hàng TMCP Ngoại thương Việt Nam (Vietcombank)",
        "amount": "10.000.000đ/suất + Cơ hội thực tập",
        "category": "external",
        "gpa_required": 3.2,
        "deadline": "15/06/2026",
        "requirements": (
            "- Sinh viên năm 3, 4 các trường ĐH đối tác (bao gồm HVNH)\n"
            "- GPA ≥ 3.2/4.0\n"
            "- Điểm rèn luyện ≥ 80\n"
            "- Có hoạt động ngoại khóa nổi bật (CLB, tình nguyện, NCKH)\n"
            "- Ưu tiên ngành: Tài chính - Ngân hàng, CNTT, Kế toán - Kiểm toán"
        ),
        "image_url": "http://localhost:9005/hvnh-documents/scholarships/vietcombank.png",
        "description": (
            "Học bổng 'Chắp cánh Ước mơ' là chương trình CSR hàng năm của Vietcombank, "
            "trao tặng cho sinh viên xuất sắc tại các trường ĐH đối tác chiến lược.\n\n"
            "HVNH là đối tác Tier 1 của Vietcombank, được phân bổ 15 suất học bổng/năm.\n\n"
            "Quyền lợi:\n"
            "- 10.000.000đ/suất\n"
            "- Chứng nhận từ Chủ tịch HĐQT Vietcombank\n"
            "- Ưu tiên vào vòng phỏng vấn thực tập tại Vietcombank\n"
            "- Tham gia Mentor Program với nhân viên cấp Senior VCB\n\n"
            "Nộp hồ sơ qua Phòng CTSV HVNH hoặc website Vietcombank trước 15/06/2026."
        ),
    },
]


def ingest_single_scholarship(scholarship_data: dict) -> dict:
    """Nạp một học bổng đơn lẻ vào ChromaDB."""
    sc_id = scholarship_data.get("scholarship_id", str(uuid.uuid4()))
    title = scholarship_data.get("title", "Học bổng")
    description = scholarship_data.get("description", "")
    requirements = scholarship_data.get("requirements", "")

    full_text = f"{title}\n\n{description}"
    if requirements:
        full_text += f"\n\nYêu cầu ứng tuyển:\n{requirements}"

    extra_metadata = {
        "scholarship_id": sc_id,
        "title": title,
        "provider": scholarship_data.get("provider", ""),
        "amount": scholarship_data.get("amount", ""),
        "category": scholarship_data.get("category", "internal"),
        "gpa_required": str(scholarship_data.get("gpa_required", 0)),
        "deadline": scholarship_data.get("deadline", ""),
        "image_url": scholarship_data.get("image_url", ""),
        "doc_type": "scholarship",
    }

    chunks_indexed = ingest_text_to_collection(
        collection_name=settings.COLLECTION_SCHOLARSHIPS,
        text=full_text,
        source=f"{settings.COLLECTION_SCHOLARSHIPS}_{sc_id}",
        extra_metadata=extra_metadata,
        chunk_size=800,
        chunk_overlap=80,
    )

    logger.info(f"[Ingest] '{title}' → {chunks_indexed} chunks")
    return {"scholarship_id": sc_id, "title": title, "chunks": chunks_indexed}


def ingest_all_sample_scholarships():
    """Nạp toàn bộ học bổng mẫu vào ChromaDB."""
    print("🎓 Bắt đầu nạp dữ liệu học bổng vào ChromaDB...")
    success, failed = 0, 0
    for sc in SAMPLE_SCHOLARSHIPS:
        try:
            r = ingest_single_scholarship(sc)
            flag = "🏛️" if sc.get("category") == "internal" else "🌐"
            print(f"   ✅ {flag} [{r['scholarship_id']}] {r['title']} ({r['chunks']} chunks)")
            success += 1
        except Exception as e:
            print(f"   ❌ Lỗi khi nạp '{sc.get('title', '')}': {e}")
            failed += 1

    print(f"\n✅ Hoàn tất! Thành công: {success} | Thất bại: {failed}")
    return {"success": success, "failed": failed}


if __name__ == "__main__":
    ingest_all_sample_scholarships()
