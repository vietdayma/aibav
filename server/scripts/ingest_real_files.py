import os
import sys

# Đảm bảo script có thể chạy từ bất kỳ thư mục nào
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from server.services.data_pipeline import quick_ingest
from server.core.logging_config import setup_logger

logger = setup_logger("script.ingest_real_files")

def main():
    upload_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'data_uploads'))
    
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
        logger.info(f"Đã tạo thư mục: {upload_dir}. Hãy copy file PDF/Word vào đây!")
        return

    # Liệt kê tất cả file trong thư mục data_uploads và các thư mục con
    files = []
    for root, dirs, filenames in os.walk(upload_dir):
        for f in filenames:
            rel_dir = os.path.relpath(root, upload_dir)
            rel_path = os.path.join(rel_dir, f) if rel_dir != "." else f
            files.append(rel_path)
    
    if not files:
        logger.warning(f"Thư mục '{upload_dir}' đang trống!")
        print(f"\n👉 HƯỚNG DẪN: Hãy copy các file tài liệu thật của bạn (PDF, DOCX, TXT) vào thư mục:\n{upload_dir}\n(Bạn có thể tạo thư mục con bên trong)\nSau đó chạy lại script này.")
        return

    print("\n📦 CÁC TÀI LIỆU TÌM THẤY TRONG data_uploads:")
    for i, f in enumerate(files):
        print(f"  [{i+1}] {f}")

    print("\n🎯 CHỌN KHO (COLLECTION) ĐỂ NẠP DỮ LIỆU:")
    print("  [1] BAV_Knowledge_Base       (Quy chế, Quy định chung)")
    print("  [2] BAV_Regulations          (Quy chế đào tạo)")
    print("  [3] BAV_IT_Knowledge_Base    (Tài liệu học tập IT, lập trình)")
    print("  [4] BAV_Academic_Sources     (Nguồn đối soát đạo văn - Khóa luận cũ)")
    print("  [5] BAV_Job_JD_Cache         (JD Tuyển dụng)")
    print("  [6] BAV_Events               (Sự kiện, hội thảo)")
    
    col_map = {
        "1": "BAV_Knowledge_Base",
        "2": "BAV_Regulations",
        "3": "BAV_IT_Knowledge_Base",
        "4": "BAV_Academic_Sources",
        "5": "BAV_Job_JD_Cache",
        "6": "BAV_Events"
    }
    
    choice = input("\nNhập số tương ứng với kho muốn nạp (1-6): ").strip()
    target_collection = col_map.get(choice)
    
    if not target_collection:
        print("Lựa chọn không hợp lệ. Hủy bỏ.")
        return

    print(f"\n🚀 BẮT ĐẦU NẠP DỮ LIỆU VÀO: {target_collection}")
    
    success_count = 0
    for rel_path in files:
        file_path = os.path.join(upload_dir, rel_path)
        print(f"\n⏳ Đang xử lý: {rel_path}...")
        try:
            with open(file_path, "rb") as file_obj:
                raw_bytes = file_obj.read()
                
            # Xác định doc_type cơ bản
            doc_type = "general"
            if target_collection == "BAV_Academic_Sources": doc_type = "nguon_doi_soat"
            elif target_collection == "BAV_IT_Knowledge_Base": doc_type = "tai_lieu_hoc_tap"
            elif target_collection == "BAV_Regulations": doc_type = "quy_che"

            # Tên file gốc (bỏ đường dẫn thư mục)
            filename = os.path.basename(rel_path)

            # Chạy hàm ingest (bóc tách, làm sạch, chunk, lưu ChromaDB, cất MinIO)
            result = quick_ingest(
                collection_name=target_collection,
                source=filename,
                doc_type=doc_type,
                raw_bytes=raw_bytes,
                filename=filename
            )
            
            if result.get("status") == "committed":
                chunks = result.get("chunks_committed", 0)
                print(f"✅ Thành công! Đã cắt được {chunks} chunks và lưu vào ChromaDB & MinIO.")
                success_count += 1
            else:
                print(f"❌ Thất bại: {result.get('message')}")
                
        except Exception as e:
            print(f"❌ Lỗi khi xử lý file {rel_path}: {e}")

    print(f"\n🎉 HOÀN TẤT! Đã nạp thành công {success_count}/{len(files)} file vào {target_collection}.")
    print("👉 Hãy làm mới trang Dashboard trên Frontend để xem sự thay đổi!")

if __name__ == "__main__":
    main()
