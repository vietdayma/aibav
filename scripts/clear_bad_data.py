import sys
import os
sys.path.append(os.getcwd())

from server.core.database import SessionLocal
from server.models.documents import Document
import os

from sqlalchemy import text

def delete_junk_docs_raw():
    db = SessionLocal()
    try:
        # Xóa các document có tiêu đề "Giới thiệu" hoặc URL kết thúc bằng #
        db.execute(text("DELETE FROM documents WHERE title = 'Giới thiệu' OR source_url LIKE '%#'"))
        db.commit()
        print("Done (Raw SQL).")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    delete_junk_docs_raw()
