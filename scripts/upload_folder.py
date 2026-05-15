"""
upload_folder.py — Upload toàn bộ folder tài liệu vào Vector DB

Cách dùng:
  # Upload giáo trình môn Lập trình OOP:
  python scripts/upload_folder.py --agent it --folder "C:/TaiLieu/LT_OOP" --subject LT_OOP

  # Upload đồ án mẫu cho Plagiarism:
  python scripts/upload_folder.py --agent plagiarism --folder "C:/TaiLieu/DoAn" --source-type do_an

  # Upload nhiều môn cùng lúc (mỗi subfolder = 1 môn):
  python scripts/upload_folder.py --agent it --folder "C:/TaiLieu" --auto-subject

Options:
  --agent        : it | plagiarism
  --folder       : Đường dẫn folder chứa tài liệu
  --subject      : Tên môn học (chỉ dùng cho --agent it)
  --source-type  : do_an | luan_van | bai_bao (chỉ dùng cho --agent plagiarism)
  --chunk-size   : Kích thước chunk (mặc định: 1000 cho IT, 400 cho Plagiarism)
  --auto-subject : Tự lấy tên subfolder làm tên môn
  --host         : URL backend (mặc định: http://localhost:8000)
  --recursive    : Quét cả subfolder

Hỗ trợ: PDF, DOCX, DOC, TXT, PPTX
"""

import os
import sys
import argparse
import time
from pathlib import Path

try:
    import requests
except ImportError:
    print("❌ Thiếu thư viện requests. Chạy: pip install requests")
    sys.exit(1)

# ── Màu sắc terminal ─────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RESET  = "\033[0m"
BOLD   = "\033[1m"

SUPPORTED_EXTS = {".pdf", ".docx", ".doc", ".txt", ".pptx", ".ppt"}


def find_files(folder: Path, recursive: bool = False) -> list[Path]:
    """Tìm tất cả file tài liệu trong folder."""
    files = []
    if recursive:
        for ext in SUPPORTED_EXTS:
            files.extend(folder.rglob(f"*{ext}"))
    else:
        for ext in SUPPORTED_EXTS:
            files.extend(folder.glob(f"*{ext}"))
    return sorted(files)


def upload_it_study(file_path: Path, subject: str, doc_type: str,
                    chunk_size: int, host: str) -> dict:
    """Upload 1 file vào IT Study (it_knowledge_base)."""
    url = f"{host}/api/v1/agents/it-study/admin/ingest"
    with open(file_path, "rb") as f:
        resp = requests.post(
            url,
            files={"file": (file_path.name, f, "application/octet-stream")},
            data={
                "subject": subject,
                "doc_type": doc_type,
                "chunk_size": str(chunk_size),
            },
            timeout=300,  # file lớn cần thời gian
        )
    resp.raise_for_status()
    return resp.json()


def upload_plagiarism(file_path: Path, source_type: str, author: str,
                      year: str, chunk_size: int, host: str) -> dict:
    """Upload 1 file vào Plagiarism (academic_sources)."""
    url = f"{host}/api/v1/agents/plagiarism/admin/ingest"
    with open(file_path, "rb") as f:
        resp = requests.post(
            url,
            files={"file": (file_path.name, f, "application/octet-stream")},
            data={
                "source_type": source_type,
                "author": author,
                "year": year,
                "chunk_size": str(chunk_size),
            },
            timeout=300,
        )
    resp.raise_for_status()
    return resp.json()


def print_progress(current: int, total: int, filename: str):
    bar_len = 30
    filled = int(bar_len * current / total)
    bar = "█" * filled + "░" * (bar_len - filled)
    pct = int(100 * current / total)
    print(f"\r  [{bar}] {pct}% ({current}/{total}) {filename[:40]:<40}", end="", flush=True)


def run_upload(args):
    folder = Path(args.folder)
    host   = args.host.rstrip("/")

    if not folder.exists():
        print(f"{RED}❌ Folder không tồn tại: {folder}{RESET}")
        sys.exit(1)

    # ── Auto subject mode: mỗi subfolder = 1 môn ─────────────────────────────
    if args.auto_subject and args.agent == "it":
        subfolders = [d for d in folder.iterdir() if d.is_dir()]
        if not subfolders:
            # Không có subfolder → treat chính folder là 1 môn
            subfolders = [folder]
            print(f"{YELLOW}⚠️  Không có subfolder, xử lý toàn bộ folder '{folder.name}'{RESET}")

        print(f"\n{BOLD}{CYAN}📚 Auto-subject mode: {len(subfolders)} môn học{RESET}")
        for sf in subfolders:
            print(f"   • {sf.name}")
        print()

        total_success = 0
        total_failed  = 0

        for sf in subfolders:
            subject_name = sf.name
            files = find_files(sf, recursive=args.recursive)
            if not files:
                print(f"  {YELLOW}⚠️  [{subject_name}] Không có file tài liệu{RESET}")
                continue

            print(f"\n{BOLD}📖 Môn: {subject_name} ({len(files)} files){RESET}")
            s, f = _upload_batch(files, args, host, subject=subject_name)
            total_success += s
            total_failed  += f

        _print_summary(total_success, total_failed)
        return

    # ── Single folder mode ───────────────────────────────────────────────────
    files = find_files(folder, recursive=args.recursive)

    if not files:
        print(f"{RED}❌ Không tìm thấy file nào ({', '.join(SUPPORTED_EXTS)}) trong: {folder}{RESET}")
        sys.exit(1)

    label = args.subject if args.agent == "it" else args.source_type
    print(f"\n{BOLD}{CYAN}🚀 Upload {len(files)} file → [{label}]{RESET}")
    print(f"   Folder : {folder}")
    print(f"   Host   : {host}")
    print(f"   Agent  : {args.agent}")
    print()

    s, f = _upload_batch(files, args, host, subject=getattr(args, "subject", "general"))
    _print_summary(s, f)


def _upload_batch(files: list, args, host: str, subject: str = "general") -> tuple[int, int]:
    chunk_size = args.chunk_size
    if chunk_size == 0:
        chunk_size = 1000 if args.agent == "it" else 400

    success_count = 0
    failed_files  = []

    for idx, file_path in enumerate(files, start=1):
        size_kb = file_path.stat().st_size // 1024
        print_progress(idx, len(files), file_path.name)

        t0 = time.time()
        try:
            if args.agent == "it":
                result = upload_it_study(
                    file_path,
                    subject=subject,
                    doc_type=getattr(args, "doc_type", "it_study"),
                    chunk_size=chunk_size,
                    host=host,
                )
                chunks = result.get("chunks_committed", "?")
            else:
                result = upload_plagiarism(
                    file_path,
                    source_type=getattr(args, "source_type", "do_an"),
                    author=getattr(args, "author", ""),
                    year=getattr(args, "year", ""),
                    chunk_size=chunk_size,
                    host=host,
                )
                chunks = result.get("chunks_committed", "?")

            elapsed = round(time.time() - t0, 1)
            print(f"\r  {GREEN}✅ {file_path.name[:50]:<50}{RESET} "
                  f"→ {chunks} chunks | {size_kb}KB | {elapsed}s")
            success_count += 1

        except requests.exceptions.HTTPError as e:
            print(f"\r  {RED}❌ {file_path.name[:50]:<50}{RESET} "
                  f"→ HTTP {e.response.status_code}: {e.response.text[:80]}")
            failed_files.append((file_path.name, str(e)))
        except requests.exceptions.ConnectionError:
            print(f"\r  {RED}❌ Không kết nối được Backend ({host}){RESET}")
            sys.exit(1)
        except Exception as e:
            print(f"\r  {RED}❌ {file_path.name[:40]}{RESET} → {str(e)[:80]}")
            failed_files.append((file_path.name, str(e)))

    return success_count, len(failed_files)


def _print_summary(success: int, failed: int):
    total = success + failed
    print(f"\n{'='*55}")
    print(f"{BOLD}📊 Kết quả:{RESET}")
    print(f"   ✅ Thành công : {GREEN}{success}/{total}{RESET}")
    if failed:
        print(f"   ❌ Thất bại   : {RED}{failed}/{total}{RESET}")
    print(f"{'='*55}")
    if success > 0:
        print(f"\n{GREEN}🎉 Dữ liệu đã vào Vector DB! Agent có thể hỏi đáp ngay.{RESET}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Upload folder tài liệu vào Vector DB (ChromaDB)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--agent",       required=True, choices=["it", "plagiarism"],
                        help="it = IT Study | plagiarism = Plagiarism Checker")
    parser.add_argument("--folder",      required=True,
                        help="Đường dẫn folder tài liệu")
    parser.add_argument("--subject",     default="general",
                        help="[IT] Tên môn học (vd: LT_OOP, CSDL)")
    parser.add_argument("--doc-type",    default="it_study",
                        dest="doc_type",
                        help="[IT] Loại: it_study/lecture/exercise/exam")
    parser.add_argument("--source-type", default="do_an",
                        dest="source_type",
                        help="[Plagiarism] do_an/luan_van/bai_bao/tap_chi")
    parser.add_argument("--author",      default="",
                        help="[Plagiarism] Tên tác giả")
    parser.add_argument("--year",        default="",
                        help="[Plagiarism] Năm công bố")
    parser.add_argument("--chunk-size",  type=int, default=0,
                        dest="chunk_size",
                        help="Kích thước chunk (0 = tự động: IT=1000, Plagiarism=400)")
    parser.add_argument("--host",        default="http://localhost:8000",
                        help="URL backend (mặc định: http://localhost:8000)")
    parser.add_argument("--recursive",   action="store_true",
                        help="Quét cả subfolder")
    parser.add_argument("--auto-subject", action="store_true",
                        dest="auto_subject",
                        help="[IT] Tự lấy tên subfolder làm tên môn")

    args = parser.parse_args()
    run_upload(args)


if __name__ == "__main__":
    main()
