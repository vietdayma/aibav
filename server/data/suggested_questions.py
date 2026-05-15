"""
Suggested Questions Data — Bộ câu hỏi gợi ý dựa trên dữ liệu thật.
Được trích xuất từ các văn bản quy chế, ngành học và công cụ thực tế của hệ thống.
"""

SUGGESTED_QUESTIONS = {
    "quydinh": [
        "Trình bày chi tiết Quy chế đào tạo đại học chính quy của Học viện Ngân hàng?",
        "Xin cho biết các quy định về việc xét điểm rèn luyện đối với sinh viên?",
        "Tóm tắt thủ tục và điều kiện đăng ký thi lại, học lại các học phần?",
        "Lịch trình và quy định xin cấp các loại giấy xác nhận sinh viên?"
    ],
    "hocbong": [
        "Nêu cụ thể điều kiện và quy trình xét học bổng Khuyến khích học tập?",
        "Học viện Ngân hàng hiện đang có những chương trình Học bổng tài trợ nào từ các Ngân hàng?",
        "Sinh viên năm nhất làm thế nào để tiếp cận các loại học bổng của Thống đốc NHNN?",
        "Có những loại học bổng nào hỗ trợ cho sinh viên có hoàn cảnh đặc biệt khó khăn?"
    ],
    "nghiencuu": [
        "Những định hướng chuyên môn và chủ đề Nghiên cứu khoa học sinh viên năm nay là gì?",
        "Nêu các biểu mẫu và quy định trình bày một bài báo cáo NCKH chuẩn?",
        "Quy chế khen thưởng và cộng điểm cho sinh viên đạt giải NCKH các cấp?",
        "Tôi muốn tìm hiểu các bài báo nổi bật trên Tạp chí Khoa học & Đào tạo Ngân hàng."
    ],
    "tuyendung": [
        "Phân tích JD và hướng dẫn tôi ứng tuyển vị trí Thực tập sinh Ngân hàng Thương mại.",
        "Những kỹ năng nào đang được các công ty Fintech yêu cầu cao ở sinh viên IT?",
        "Dựa vào JD của vị trí Chuyên viên Phân tích Dữ liệu, đánh giá giúp tôi những điểm còn thiếu.",
        "Tìm hiểu các cơ hội việc làm bán thời gian đang được đăng trên cổng thông tin sinh viên."
    ],
    "sukien": [
        "Tóm tắt các sự kiện, hội thảo và tọa đàm sắp diễn ra tại Học viện Ngân hàng.",
        "Thông tin chi tiết về các cuộc thi học thuật dành cho sinh viên kinh tế và CNTT?",
        "Hướng dẫn cách đăng ký tham gia các chương trình ngoại khóa và tọa đàm nghề nghiệp.",
        "Có những hoạt động Đoàn - Hội nào đáng chú ý trong tháng này không?"
    ],
    "it_study": [
        "Giải thích chi tiết thuật toán Dijkstra và ứng dụng của nó bằng mã nguồn Python.",
        "Hướng dẫn tôi cách deploy một ứng dụng ReactJS và FastAPI lên server.",
        "Phân tích lỗi 'CORS error' thường gặp khi kết nối Frontend với Backend và cách xử lý.",
        "Cấu trúc dữ liệu nào phù hợp nhất để xây dựng hệ thống gợi ý sản phẩm (Recommendation System)?"
    ],
    "plagiarism": [
        "Kiểm tra đoạn văn này xem trùng lặp bao nhiêu phần trăm so với kho lưu trữ đồ án.",
        "Phân tích mức độ đạo văn đoạn code này so với các mã nguồn mở có sẵn.",
        "Gợi ý cho tôi cách diễn đạt lại (paraphrase) đoạn văn sau để giảm tỷ lệ trùng lặp.",
        "Cho tôi biết lời khuyên để trích dẫn nguồn đúng chuẩn APA trong luận văn."
    ],
    "chatbot": [
        "Học viện Ngân hàng có bao nhiêu ngành đào tạo và chuẩn đầu ra như thế nào?",
        "Làm thế nào để tra cứu lịch trình các sự kiện, tọa đàm sắp tới?",
        "Thông tin liên hệ các khoa và phòng ban chức năng của nhà trường?",
        "Tôi muốn biết thêm về các chính sách học bổng và hỗ trợ sinh viên."
    ]
}

def get_suggestions_by_agent(agent_type: str) -> list[str]:
    """Trả về danh sách câu hỏi gợi ý cho từng agent."""
    mapping = {
        "quydinh": "quydinh",
        "hocbong": "hocbong", 
        "tuvan": "tuvan",
        "nghiencuu": "nghiencuu",
        "tuyendung": "tuyendung",
        "sukien": "sukien",
        "it_study": "it_study",
        "plagiarism": "plagiarism",
        "chatbot": "chatbot"
    }
    
    key = mapping.get(agent_type, "chatbot")
    return SUGGESTED_QUESTIONS.get(key, [])
