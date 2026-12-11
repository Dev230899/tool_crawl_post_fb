
import os
import json
import pandas as pd
import re
import glob
from config import (
    VPS_KEYWORDS,
    CODE_KEYWORDS,
    AI_KEYWORDS,
    GAME_KEYWORDS,
    MAX_GROUPS_PER_KEYWORD,
    SCROLL_LIMIT,
    OUTPUT_CSV,
    OUTPUT_JSON
)

from crawler import FacebookCrawler
from parser import extract_groups


KEYWORD_CATEGORIES = {
    "VPS_KEYWORDS": VPS_KEYWORDS,
    "CODE_KEYWORDS": CODE_KEYWORDS,
    "AI_KEYWORDS": AI_KEYWORDS,
    "GAME_KEYWORDS": GAME_KEYWORDS,
}


def save_json(all_groups):
    """Lưu JSON an toàn sau mỗi lần cập nhật."""

    os.makedirs(os.path.dirname(OUTPUT_JSON) or ".", exist_ok=True)

    temp_file = OUTPUT_JSON + ".tmp"

    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(
            list(all_groups.values()),
            f,
            ensure_ascii=False,
            indent=4
        )
        f.flush()
        os.fsync(f.fileno())

    os.replace(temp_file, OUTPUT_JSON)


def save_csv(all_groups):
    """Cập nhật CSV."""

    os.makedirs(os.path.dirname(OUTPUT_CSV) or ".", exist_ok=True)

    pd.DataFrame(
        list(all_groups.values())
    ).to_csv(
        OUTPUT_CSV,
        index=False,
        encoding="utf-8-sig"
    )


def load_existing_data():
    """
    Load dữ liệu từ file JSON của lần crawl gần nhất.
    """

    files = glob.glob("data/groups_*.json")

    if not files:
        print("Chưa có dữ liệu cũ")
        return {}

    # Lấy file được tạo gần nhất theo tên timestamp
    latest_file = max(files)

    print(f"Đang load dữ liệu cũ: {latest_file}")

    try:
        with open(latest_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        result = {
            group["url"]: group
            for group in data
            if group.get("url")
        }

        print(f"Đã load {len(result)} Group")

        return result

    except (json.JSONDecodeError, OSError) as e:
        print(f"Lỗi đọc file JSON: {e}")
        return {}


def main():

    os.makedirs("data", exist_ok=True)

    # Load dữ liệu cũ
    all_groups = load_existing_data()

    print(f"Đã load {len(all_groups)} Group từ dữ liệu cũ")

    crawler = FacebookCrawler()

    try:

        crawler.open_facebook()

        for category, keywords in KEYWORD_CATEGORIES.items():

            print(f"\n{'=' * 60}")
            print(f"CATEGORY: {category}")
            print(f"{'=' * 60}")

            for keyword in keywords:

                print(f"\nĐang tìm kiếm: {keyword}")

                try:

                    crawler.search_groups(keyword)
                    crawler.scroll_page(SCROLL_LIMIT)

                    groups = extract_groups(crawler.driver)

                    keyword_group_count = 0

                    for group in groups:

                        url = group.get("url")

                        if not url:
                            continue

                        # Kiểm tra giới hạn Group của keyword
                        if keyword_group_count >= MAX_GROUPS_PER_KEYWORD:
                            break

                        keyword_group_count += 1

                        is_new = url not in all_groups

                        if is_new:

                            group["category"] = [category]
                            group["matched_keywords"] = [keyword]
                     
                            all_groups[url] = group

                            print(f"[NEW] {group.get('name')}")

                        else:

                            existing = all_groups[url]

                            existing.setdefault("category", [])
                            existing.setdefault("matched_keywords", [])

                            if category not in existing["category"]:
                                existing["category"].append(category)

                            if keyword not in existing["matched_keywords"]:
                                existing["matched_keywords"].append(keyword)

                            print(f"[UPDATE] {existing.get('name')}")

                        # Lưu ngay sau mỗi Group
                        save_json(all_groups)

                    # Lưu CSV sau mỗi keyword
                    # save_csv(all_groups)

                    print(
                        f"Hoàn thành '{keyword}': "
                        f"{keyword_group_count} Group"
                    )

                except Exception as e:

                    print(f"Lỗi keyword '{keyword}': {e}")

                    # Đảm bảo dữ liệu hiện có được lưu
                    save_json(all_groups)
                    # save_csv(all_groups)

                    continue

        print("\n" + "=" * 60)
        print("CRAWLER HOÀN THÀNH")
        print("=" * 60)

        print(f"Tổng Group: {len(all_groups)}")

        for category in KEYWORD_CATEGORIES:

            count = sum(
                category in group.get("category", [])
                for group in all_groups.values()
            )

            print(f"{category}: {count}")

        print(f"JSON: {OUTPUT_JSON}")
        print(f"CSV: {OUTPUT_CSV}")

    finally:

        # Lưu lần cuối khi kết thúc hoặc có lỗi
        save_json(all_groups)
        # save_csv(all_groups)

        crawler.close()


if __name__ == "__main__":
    main()
