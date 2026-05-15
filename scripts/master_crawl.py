import asyncio
import sys
import os
import argparse

# Thêm root dự án vào path
sys.path.append(os.getcwd())

from server.services.deep_crawl_regulation import deep_crawl_regulation_listing
from server.data.hvnh_urls import HVNH_CRAWL_URLS
from server.core.logging_config import setup_logger

logger = setup_logger("scripts.master_crawl")

async def master_crawl():
    parser = argparse.ArgumentParser(description="HVNH Master Crawler - Thu thập dữ liệu từ các nguồn đã khai báo.")
    parser.add_argument("--all", action="store_true", help="Crawl toàn bộ danh sách URL không phân biệt priority.")
    parser.add_argument("--priority", type=int, choices=[1, 2, 3], help="Crawl theo mức độ ưu tiên (1, 2 hoặc 3).")
    parser.add_argument("--type", type=str, help="Crawl theo loại tài liệu (doc_type), ví dụ: quy_che, thong_bao.")
    parser.add_argument("--limit", type=int, default=10, help="Số lượng bài viết tối đa cho mỗi nguồn (default: 10).")
    
    # Dùng parse_known_args để tránh lỗi khi dev environment truyền tham số lạ
    args, unknown = parser.parse_known_args()

    # Lọc danh sách URL dựa trên tham số
    target_urls = HVNH_CRAWL_URLS
    
    if not args.all:
        if args.priority:
            target_urls = [u for u in target_urls if u["priority"] == args.priority]
        elif args.type:
            target_urls = [u for u in target_urls if u["doc_type"] == args.type]
        else:
            # Mặc định chỉ lấy Priority 1 nếu không truyền gì
            target_urls = [u for u in target_urls if u["priority"] == 1]
            print("💡 Lưu ý: Đang chạy chế độ mặc định (Priority 1). Dùng --all để crawl toàn bộ.")

    print(f"🔥 BẮT ĐẦU CRAWL TỔNG LỰC ({len(target_urls)} nguồn đích)")
    
    total_new = 0
    results_summary = []

    for entry in target_urls:
        url = entry["url"]
        doc_type = entry["doc_type"]
        title = entry["title"]
        
        print(f"\n────────────────────────────────────────────────────────")
        print(f"📡 Đang crawl: {title} (Type: {doc_type})")
        
        try:
            result = await deep_crawl_regulation_listing(
                listing_url=url,
                doc_type=doc_type,
                max_articles=args.limit,
                dry_run=False
            )
            
            total_new += result.get("total_new", 0)
            results_summary.append({
                "title": title,
                "new": result.get("total_new"),
                "skipped": result.get("total_skipped"),
                "failed": result.get("total_failed")
            })
            
            print(f"✅ Xong: {result.get('total_new')} mới | {result.get('total_skipped')} cũ")
            
            # Delay nhẹ giữa các nguồn để tránh bị chặn
            await asyncio.sleep(1)
            
        except Exception as e:
            print(f"❌ Lỗi khi crawl {title}: {e}")
            logger.error(f"Error crawling {title}: {e}")

    print(f"\n{'='*60}")
    print(f"🏁 MASTER CRAWL HOÀN TẤT")
    print(f"Tổng tài liệu mới được nạp: {total_new}")
    print(f"{'='*60}")
    
    for r in results_summary:
        print(f" {r['title']}: +{r['new']} new, {r['skipped']} skipped")

if __name__ == "__main__":
    asyncio.run(master_crawl())
