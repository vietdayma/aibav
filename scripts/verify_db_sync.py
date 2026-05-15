import sys
import os
# Thêm root dự án vào path TRƯỚC khi import server
sys.path.append(os.getcwd())

from sqlalchemy import text
from server.core.database import SessionLocal, engine
from server.models.documents import Document

def verify():
    print("🔍 Kiểm tra schema và record...")
    db = SessionLocal()
    try:
        # 1. Kiểm tra schema
        with engine.connect() as conn:
            result = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='documents' AND column_name IN ('raw_file_path', 'processed_file_path')"))
            columns = [row[0] for row in result]
            print(f"Cột tìm thấy: {columns}")
        
        # 2. Thử cập nhật record mới nhất (nếu có) để test
        doc = db.query(Document).order_by(Document.created_at.desc()).first()
        if doc:
            print(f"Kiểm tra Document: {doc.title}")
            doc.raw_file_path = "test/path/raw.html"
            doc.processed_file_path = "test/path/proc.md"
            db.commit()
            print("✅ Cập nhật file path giả lập thành công!")
            
            # Re-read
            db.refresh(doc)
            print(f"Raw Path lưu trữ: {doc.raw_file_path}")
        else:
            print("⚠️ Không tìm thấy document nào để test.")
            
    except Exception as e:
        print(f"❌ Lỗi verify: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    verify()
