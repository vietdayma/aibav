# Skill 06 — Security Guide

> **Nguyên tắc bảo mật tối thượng**: Không bao giờ hardcode credential.
> Mọi secret đều đọc từ `.env` thông qua `Settings` class.

---

## 1. Hai Lớp Bảo mật

### Lớp 1: JWT Bearer Token (User Authentication)
- Dùng cho: Sinh viên đăng nhập, lưu lịch sử chat
- Header: `Authorization: Bearer <token>`
- Dependency: `Depends(get_current_user)` hoặc `Depends(require_admin)`

### Lớp 2: API Key (Machine-to-Machine)
- Dùng cho: n8n webhooks, script automation, ingest pipeline
- Header: `X-API-Key: <key>`
- Dependency: `Depends(get_api_key)`

---

## 2. Import Security Utils

```python
# ✅ ĐÚNG — Luôn import từ server.core.security
from server.core.security import (
    require_admin,    # Kiểm tra JWT + role = "admin"
    get_api_key,      # Kiểm tra X-API-Key header
    create_token,     # Tạo JWT token mới
    verify_token,     # Verify JWT token
)
from server.core.config import settings

# ❌ SAI — Import trực tiếp từ jose hay tự implement JWT
from jose import jwt
token = jwt.encode({"sub": user_id}, "my_secret_key")  # Hardcode!
```

---

## 3. Bảo vệ Admin Endpoints

```python
from fastapi import APIRouter, Depends
from server.core.security import require_admin
from server.models.users import User

router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])

# ✅ ĐÚNG — require_admin là Dependency, tự động:
# 1. Kiểm tra Bearer token
# 2. Verify JWT
# 3. Lookup user từ DB
# 4. Kiểm tra user.is_active == True
# 5. Kiểm tra user.role == "admin"
# 6. Raise 401/403 nếu không thỏa mãn
@router.get("/")
async def list_users(current_admin: User = Depends(require_admin)):
    # Nếu đến được đây → current_admin đã verified là admin
    ...

@router.delete("/{user_id}")
async def delete_user(user_id: str, current_admin: User = Depends(require_admin)):
    ...
```

---

## 4. Bảo vệ n8n / Automation Endpoints

```python
from server.core.security import get_api_key

# ✅ ĐÚNG
@router.post("/ingest", dependencies=[Depends(get_api_key)])
async def ingest_data(payload: dict):
    """n8n gửi X-API-Key: BAV_Secret_2026_### trong header."""
    ...

# ✅ CŨNG ĐÚNG — Nếu cần dùng api_key trong logic
@router.post("/ingest")
async def ingest_data(payload: dict, api_key: str = Depends(get_api_key)):
    logger.info(f"Called with key: {api_key[:8]}...")
    ...
```

---

## 5. Environment Variables — KHÔNG BAO GIỜ Hardcode

```python
# ✅ ĐÚNG — Đọc từ settings
from server.core.config import settings

api_key = settings.OPENAI_API_KEY
secret = settings.SECRET_KEY
db_url = settings.DATABASE_URL
n8n_key = settings.N8N_API_KEY

# ❌ SAI — Hardcode secrets (security vulnerability, git leak risk)
api_key = "sk-proj-abc123..."         # OpenAI key
secret = "my_super_secret_key"        # JWT secret  
db_url = "postgresql://admin:pass@..."# DB credentials
n8n_key = "BAV_Secret_2026_###"       # API key
```

---

## 6. `.env` File Rules

```bash
# ✅ .env file (KHÔNG commit lên git — đã có trong .gitignore)
SECRET_KEY=<random_64_char_hex>
DATABASE_URL=postgresql://user:password@localhost:5432/hvnh_db
OPENAI_API_KEY=sk-proj-...
N8N_API_KEY=BAV_Secret_2026_###
CHROMA_DB_HOST=localhost
CHROMA_DB_PORT=8001

# ✅ .env.example (commit lên git — chỉ chứa KEY names, không có value thật)
SECRET_KEY=your_secret_key_here
DATABASE_URL=postgresql://user:password@host:port/db
OPENAI_API_KEY=sk-proj-your-key-here
N8N_API_KEY=your_n8n_api_key_here
```

---

## 7. Tạo Token (Login Flow)

```python
# server/routers/auth_router.py
from server.core.security import create_token, verify_token

@router.post("/login")
async def login(credentials: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, credentials.email, credentials.password)
    if not user:
        raise HTTPException(status_code=401, detail="Sai email hoặc mật khẩu")
    
    # ✅ ĐÚNG — Dùng create_token từ security module
    token = create_token(
        payload={
            "sub": str(user.id),   # subject = user UUID
            "email": user.email,
            "role": user.role,
        },
        expires_hours=8,           # 8 giờ (đã được cấu hình trong security.py)
    )
    
    return {"access_token": token, "token_type": "bearer", "user": {...}}
```

---

## 8. CORS Configuration

```python
# ✅ ĐÚNG — Whitelist cụ thể các origin (trong main.py)
origins = [
    "http://localhost:3000",        # React dev
    "http://localhost:5173",        # Vite dev
    "http://bavassistant.io.vn",    # Production HTTP
    "https://bavassistant.io.vn",   # Production HTTPS
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
)

# ❌ SAI — Allow all origins (security risk)
app.add_middleware(CORSMiddleware, allow_origins=["*"])
```

---

## 9. Security Headers (đã có trong main.py)

```python
# SecurityHeadersMiddleware đã được apply global trong main.py
# Đừng add lại — chỉ cần biết các headers này đã được set:

# X-Frame-Options: DENY                     → Chống clickjacking
# X-Content-Type-Options: nosniff           → Chống MIME sniffing
# X-XSS-Protection: 1; mode=block          → Chống XSS (legacy)
# Referrer-Policy: strict-origin-when-cross-origin
# Strict-Transport-Security: ...           → HTTPS only (production)
```

---

## 10. Password Hashing

```python
# ✅ ĐÚNG — Dùng passlib bcrypt
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(plain: str) -> str:
    return pwd_context.hash(plain)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

# ❌ SAI — KHÔNG bao giờ lưu plain text password
user.password = credentials.password           # Plain text!
user.password = md5(credentials.password)      # MD5 is broken!
user.password = sha1(credentials.password)     # SHA1 is broken!
```
