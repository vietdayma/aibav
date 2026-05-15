import asyncio
import sys
import os
import traceback

# Thêm root dự án vào path
sys.path.append(os.getcwd())

from server.services.deep_crawl_regulation import deep_crawl_regulation_listing

async def debug_crawl():
    url = "https://hvnh.edu.vn/pdt/vn/qdhvnh"
    print(f"DEBUG: Crawling {url}")
    try:
        result = await deep_crawl_regulation_listing(
            listing_url=url,
            doc_type="quy_che",
            max_articles=1,
            dry_run=False
        )
        print("Result:", result)
    except Exception:
        print("\n🔥 TRACEBACK 🔥")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_crawl())
