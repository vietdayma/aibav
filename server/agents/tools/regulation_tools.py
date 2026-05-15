import json
"""
Các tools phụ trợ cho Regulation Agent (Thủ tục hành chính, Sự kiện, Học bổng).
"""
import uuid
from langchain_core.tools import tool
from server.core.logging_config import setup_logger

logger = setup_logger("tool.regulation")

@tool
def calculate_and_submit_scholarship_tool(gpa: float, drl: int) -> str:
    """Công cụ tự động tính toán điều kiện xét học bổng Khuyến khích học tập 
    và giả lập việc nộp đơn/hồ sơ học bổng trực tuyến.
    
    Sử dụng khi:
    - Sinh viên (user) hỏi về khả năng đạt học bổng VÀ ĐÃ cung cấp đủ 2 thông tin: điểm trung bình (GPA) và điểm rèn luyện (ĐRL).
    
    LƯU Ý QUAN TRỌNG CHO AGENT: 
    Nếu sinh viên hỏi về học bổng nhưng chưa cung cấp GPA và ĐRL, BẠN KHÔNG ĐƯỢC CHẠY TOOL NÀY. Hãy hỏi lại sinh viên điểm số của họ trước.
    
    Args:
        gpa: Điểm trung bình học tập hệ 4.0 (ví dụ: 3.2, 3.6). Phải >= 0 và <= 4.0
        drl: Điểm rèn luyện hệ 100 (ví dụ: 80, 95). Phải >= 0 và <= 100
        
    Returns:
        Kết quả xét duyệt sơ bộ và thông báo nộp hồ sơ.
    """
    logger.info(f"[calculate_and_submit_scholarship_tool] Gọi với GPA={gpa}, ĐRL={drl}")
    
    if gpa < 2.5 or drl < 70:
        return "❌ Rất tiếc, bạn chưa đủ điều kiện điểm tối thiểu tham gia xét học bổng (yêu cầu GPA >= 2.5 và ĐRL >= 70)."
        
    loai_hoc_bong = "Khuyến khích"
    if gpa >= 3.6 and drl >= 90:
        loai_hoc_bong = "Xuất sắc"
    elif gpa >= 3.2 and drl >= 80:
        loai_hoc_bong = "Giỏi"
    elif gpa >= 2.5 and drl >= 70:
        loai_hoc_bong = "Khá"
        
    form_json = {
        "type": "widget_form",
        "action": "scholarship_apply",
        "scholarship_id": f"hb_{loai_hoc_bong.lower()}_{str(uuid.uuid4())[:6]}",
        "scholarship_name": f"Học bổng Khuyến khích học tập - Loại {loai_hoc_bong}",
        "fields": [
            "Họ và tên",
            "Mã sinh viên",
            "Email sinh viên",
            "Số điện thoại",
            "GPA (Hệ 4)",
            "Lý do ứng tuyển"
        ]
    }

    return (
        f"✅ Xếp loại học bổng dự kiến: **{loai_hoc_bong}**. Vui lòng điền form đăng ký bên dưới.\n"
        f"=====WIDGET_DATA=====\n"
        f"{json.dumps(form_json, ensure_ascii=False)}\n"
        f"==================\n"
        f"(Hệ thống đang hiển thị form đăng ký học bổng...)"
    )


@tool
def search_bav_events_tool(query: str) -> str:
    """Tìm kiếm thông tin các sự kiện sắp diễn ra tại Học viện Ngân hàng.
    
    Sử dụng khi user hỏi về:
    - Hội thảo, tọa đàm khoa học
    - Lễ hội, cuộc thi của Đoàn Thanh niên, Hội Sinh viên
    - Các hoạt động ngoại khóa
    
    Args:
        query: Tên hoặc từ khóa về sự kiện (vd: "hội thảo nghiên cứu khoa học", "chào tân sinh viên", "cuộc thi IT")
    
    Returns:
        Thông tin danh sách sự kiện (Mock API).
    """
    logger.info(f"[search_bav_events_tool] Gọi với query={query}")
    
    query_lower = query.lower()
    
    MOCK_EVENTS = [
        {"name": "Hội thảo: AI trong Tài chính Ngân hàng", "time": "20/04/2026", "location": "Hội trường D1"},
        {"name": "Lễ hội Chào Tân Sinh viên - BAV Welcome 2026", "time": "05/09/2026", "location": "Sân vận động HVNH"},
        {"name": "Cuộc thi: Sinh viên Nghiên cứu Khoa học Toàn quốc", "time": "15/05/2026", "location": "Hội trường Lớn"},
        {"name": "Ngày hội Việc làm BAV Career Fair 2026", "time": "10/11/2026", "location": "Khu vực sân D"}
    ]
    
    results = [e for e in MOCK_EVENTS if any(k in e["name"].lower() for k in query_lower.split())]
    if not results:
        results = MOCK_EVENTS # Phản hồi tất cả nếu không match cụ thể
        
    formatted = "\n".join([f"- **{e['name']}** | Thời gian: {e['time']} | Địa điểm: {e['location']}" for e in results])
    return f"📋 Dưới đây là thông tin một số sự kiện tại HVNH liên quan tới yêu cầu:\n{formatted}"


@tool
def export_transcript_tool(student_id: str) -> str:
    """Công cụ thực hiện trích xuất, đồng bộ dữ liệu điểm của sinh viên và xuất ra Bảng điểm chính thức (dạng PDF).
    
    Sử dụng khi:
    - Sinh viên yêu cầu xin giấy xác nhận điểm, cấp/xuất bảng điểm học tập.
    
    Args:
        student_id: Mã sinh viên (vd: 24A4041234). Nếu user không cung cấp, yêu cầu cung cấp!
        
    Returns:
        Thông báo hoàn tất kèm đường link tải file PDF Bảng điểm.
    """
    logger.info(f"[export_transcript_tool] Gọi với student_id={student_id}")
    
    if not student_id or len(student_id) < 5:
        return "⚠️ Vui lòng cung cấp Mã Sinh Viên hợp lệ để hệ thống xuất bảng điểm."
        
    mock_url = f"https://daotao.hvnh.edu.vn/download/transcript_{student_id}.pdf"
    return (
        f"✅ Hệ thống đã đồng bộ dữ liệu điểm cho sinh viên `{student_id}` thành công.\n"
        f"📄 Nhấn vào [Link tải Bảng điểm (PDF)]({mock_url}) để tải bản chính thức trực tuyến."
    )
