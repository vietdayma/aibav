"""
Script: reset_demo_passwords.py
Mục đích: Cập nhật password_hash cho các tài khoản demo (demo_hash) thành bcrypt hash thực sự.

Cách dùng:
    python scripts/reset_demo_passwords.py

Mật khẩu mặc định sau khi reset: Hvnh@2024
"""

import sys
import os

# Đảm bảo import được từ root project
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passlib.context import CryptContext
from server.core.database import SessionLocal
from server.models.users import User

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Danh sách tài khoản cần reset (email → mật khẩu mới) ──────────────────────
# Bạn có thể sửa mật khẩu tùy ý cho từng tài khoản
ACCOUNTS_TO_RESET = {
    "c.lv22@hvnh.edu.vn": "Hvnh@2024",
    "b.tt23@hvnh.edu.vn": "Hvnh@2024",
    "a.nv23@hvnh.edu.vn": "Hvnh@2024",
}

# (Tùy chọn) Reset cả admin nếu cần
RESET_ADMIN = False
ADMIN_EMAIL  = "admin@hvnh.edu.vn"
ADMIN_NEW_PW = "Admin@HVNH2024"


def main():
    db = SessionLocal()
    try:
        updated = 0

        # ── Reset sinh viên demo ──────────────────────────────────────────────
        for email, new_password in ACCOUNTS_TO_RESET.items():
            user = db.query(User).filter(User.email == email).first()
            if not user:
                print(f"  [SKIP ] Không tìm thấy user: {email}")
                continue

            user.password_hash = pwd_ctx.hash(new_password)
            user.is_active = True          # đảm bảo tài khoản đang mở
            print(f"  [OK   ] Reset password cho {email!r}  →  '{new_password}'")
            updated += 1

        # ── (Tùy chọn) Reset admin ────────────────────────────────────────────
        if RESET_ADMIN:
            admin = db.query(User).filter(User.email == ADMIN_EMAIL).first()
            if admin:
                admin.password_hash = pwd_ctx.hash(ADMIN_NEW_PW)
                admin.is_active = True
                print(f"  [OK   ] Reset password admin {ADMIN_EMAIL!r}  →  '{ADMIN_NEW_PW}'")
                updated += 1
            else:
                print(f"  [SKIP ] Không tìm thấy admin: {ADMIN_EMAIL}")

        db.commit()
        print(f"\n✅  Đã cập nhật {updated} tài khoản thành công.")

    except Exception as e:
        db.rollback()
        print(f"\n❌  Lỗi: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print("=== Reset Demo Passwords ===\n")
    main()
