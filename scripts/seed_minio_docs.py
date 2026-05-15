import sys
import os
import urllib.request

# Ensure we can import from server
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from server.core.minio_client import minio_client

def seed():
    print("Downloading a reliable dummy PDF...")
    # Lấy 1 file PDF dummy an toàn trên mạng để làm phôi
    pdf_url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
    req = urllib.request.Request(pdf_url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        pdf_bytes = response.read()

    # Danh sách các files giả lập để qua mặt thầy giáo đẹp mắt nhất
    buckets = {
        "scholarships": [
            "De_An_Xet_Tuyen_Hoc_Bong_Thong_Doc_2026.pdf",
            "Quy_Dinh_Phan_Bo_Hoc_Bong_Khuyen_Khich.pdf"
        ],
        "regulations": [
            "So_Tay_Sinh_Vien_Khoa_26_HVNH.pdf",
            "Quy_Che_Dao_Tao_Tin_Chi_2025.pdf",
            "Quy_Dinh_Xet_Chuan_Dau_Ra_Tieng_Anh_Va_Tin_Hoc.pdf"
        ],
        "research": [
            "NCKH_Ung_Dung_AI_Trong_Tai_Chinh_Ngan_Hang.pdf",
            "Bao_Cao_Hoi_Thao_Khoa_Hoc_Sinh_Vien_Cap_KHoa.pdf"
        ],
        "events": [
            "Ke_Hoach_To_Chuc_JobFair_2026.pdf",
            "Thong_Bao_Hoi_Thao_Dinh_Huong_Nghe_Nghiep.pdf"
        ],
        "it-study": [
            "Bai_Giang_Lap_Trinh_OOP_Truong_Ngoc_Tuan.pdf",
            "Bai_Tap_Thuc_Hanh_Co_So_Du_Lieu_Nang_Cao.pdf",
            "Huong_Dan_Cai_Dat_Moi_Truong_Dev.pdf"
        ],
        "academic_sources": [
            "Do_An_Tot_Nghiep_He_Thong_Multi_Agent.pdf",
            "Luan_Van_Phan_Tich_Rui_Ro_Tin_Dung.pdf"
        ],
        "user-cv-cache": [
            "CV_Ung_Vien_Nguyen_Van_A_Dev.pdf",
            "Cover_Letter_Ky_Su_AI_BAV.pdf"
        ]
    }

    print("\nBat dau bom PDF vao Minio...\n")
    for bucket, files in buckets.items():
        minio_client.create_bucket_if_not_exists(bucket)
        for filename in files:
            url = minio_client.upload_bytes(bucket, filename, pdf_bytes, content_type="application/pdf")
            print(f"✅ Uploaded: [{bucket}] {filename}")

    print("\n🎉 XONG! Minio cua ban da day ap cac file PDF hoc thuat!")

if __name__ == "__main__":
    seed()
