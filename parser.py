from selenium.webdriver.common.by import By
from time import sleep, time
from datetime import datetime, timezone
from config import (
    CRAWL_STARTED_AT
)

def parse_relative_time(self, text: str) -> str | None:
    """
    Chuyển đổi chuỗi thời gian tương đối thành định dạng chuẩn.
    
    Hỗ trợ các định dạng:
    - Tiếng Việt: "hôm qua 14:15", "3 tháng 7 lúc 14:15", "2 giờ trước"
    - Viết tắt: "6d", "6w", "6m", "6y"
    - Ngày tháng: "7-15", "7-15 lúc 14:20"
    
    Args:
        text: Chuỗi thời gian cần phân tích.
        
    Returns:
        Chuỗi thời gian định dạng "YYYY-MM-DD HH:MM" hoặc None nếu không parse được.
    """
    now = datetime.now()
    text_lower = text.lower()

    # --- Trường hợp 1: "hôm qua HH:MM" ---
    if "hôm qua" in text_lower:
        match_yesterday = re.search(r"hôm qua\s*(\d{1,2}):(\d{2})", text_lower)
        if match_yesterday:
            hour = int(match_yesterday.group(1))
            minute = int(match_yesterday.group(2))
            comment_date = (now - timedelta(days=1)).replace(
                hour=hour, minute=minute, second=0, microsecond=0
            )
            return comment_date.strftime("%Y-%m-%d %H:%M")

    # --- Trường hợp 2: "DD tháng MM lúc HH:MM" (VD: 3 Tháng 7 lúc 14:15) ---
    match_absolute = re.search(
        r"(\d{1,2})\s*tháng\s*(\d{1,2})\s*lúc\s*(\d{1,2}):(\d{2})", text_lower
    )
    if match_absolute:
        day = int(match_absolute.group(1))
        month = int(match_absolute.group(2))
        hour = int(match_absolute.group(3))
        minute = int(match_absolute.group(4))
        year = now.year
        try:
            comment_datetime = datetime(year, month, day, hour, minute)
            # Nếu thời gian trong tương lai -> lùi về năm trước
            if comment_datetime > now:
                comment_datetime = datetime(year - 1, month, day, hour, minute)
            return comment_datetime.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return None

    # --- Trường hợp 3: "MM-DD" hoặc "MM-DD lúc HH:MM" ---
    match_slash = re.search(
        r"(\d{1,2})-(\d{1,2})(?:\s*lúc\s*(\d{1,2}):(\d{2}))?", text_lower
    )
    if match_slash:
        month = int(match_slash.group(1))
        day = int(match_slash.group(2))
        hour = int(match_slash.group(3)) if match_slash.group(3) else 0
        minute = int(match_slash.group(4)) if match_slash.group(4) else 0
        year = now.year
        try:
            comment_datetime = datetime(year, month, day, hour, minute)
            # Nếu thời gian trong tương lai -> lùi về năm trước
            if comment_datetime > now:
                comment_datetime = datetime(year - 1, month, day, hour, minute)
            return comment_datetime.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            return None

    # --- Trường hợp 4: "N giây/phút/giờ/ngày trước" ---
    match_vn_relative = re.search(
        r"(\d+)\s+(giây|phút|giờ|ngày)\s+trước", text_lower
    )
    if match_vn_relative:
        number = int(match_vn_relative.group(1))
        unit = match_vn_relative.group(2)

        # Map đơn vị thời gian sang timedelta
        unit_mapping = {
            "giây": timedelta(seconds=number),
            "phút": timedelta(minutes=number),
            "giờ": timedelta(hours=number),
            "ngày": timedelta(days=number),
        }
        delta = unit_mapping.get(unit)
        if delta is None:
            return None

        comment_date = now - delta
        return comment_date.strftime("%Y-%m-%d %H:%M:%S")

    # --- Trường hợp 5: Viết tắt tiếng Anh "Nd/Nw/Nm/Ny" ---
    match_relative = re.search(r"(\d+)\s*(d|w|m|y)", text_lower)
    if match_relative:
        number = int(match_relative.group(1))
        unit = match_relative.group(2)
        
        # Map đơn vị viết tắt sang timedelta
        unit_mapping = {
            "d": timedelta(days=number),           # days
            "w": timedelta(weeks=number),          # weeks
            "m": timedelta(days=30 * number),      # months (ước tính 30 ngày)
            "y": timedelta(days=365 * number),     # years (ước tính 365 ngày)
        }
        delta = unit_mapping.get(unit)
        if delta is None:
            return None
            
        comment_date = now - delta
        return comment_date.strftime("%Y-%m-%d")

    return None

def parse_member_count(value):
    if not value:
        return 0

    value = str(value).strip().upper()
    value = value.replace(" ", "").replace(",", ".")

    try:
        if value.endswith("K"):
            return int(float(value[:-1]) * 1_000)

        elif value.endswith("M"):
            return int(float(value[:-1]) * 1_000_000)

        elif value.endswith("B"):
            return int(float(value[:-1]) * 1_000_000_000)

        return int(float(value))

    except (ValueError, TypeError):
        return 0

import re

def parse_group_info(text):
    result = {
        "is_public": None,
        "member_count": None,
        "posts_per_day": None,
        "posts_per_day_is_estimate": None
    }

    if not text:
        return result

    text = text.strip()

    # Công khai / Riêng tư
    if re.search(r"công khai", text, re.I):
        result["is_public"] = True

    elif re.search(r"riêng tư", text, re.I):
        result["is_public"] = False

    # Số thành viên
    member_match = re.search(
        r"([\d.,]+\s*[KMB]?)\s*thành viên",
        text,
        re.I
    )

    if member_match:
        result["member_count"] = parse_member_count(
            member_match.group(1)
        )

    # Số bài viết/ngày
    posts_match = re.search(
        r"([\d.,]+)\s*(\+)?\s*bài viết\s*/\s*ngày",
        text,
        re.I
    )

    if posts_match:
        result["posts_per_day"] = int(
            float(posts_match.group(1).replace(",", "."))
        )

        result["posts_per_day_is_estimate"] = (
            posts_match.group(2) == "+"
        )

    return result
    
def extract_groups(driver):

    groups = {}
    table_elements = driver.find_element(By.XPATH,
            '//div[contains(@class, "x193iq5w x1xwk8fm")]'
        )

    elements = table_elements.find_elements(
        By.XPATH,
        'div[contains(@class, "x78zum5 xdt5ytf")]'
    )
    print(f"Đã tìm thấy {len(elements)} Group trên trang.")
    for element in elements:
        try:
            tag_name = element.find_element(
                By.XPATH,
                './/a[contains(@class, "x1i10hfl xjbqb8w x1ejq31n x18oe1m7 x1sy0etr xstzfhl x972fbf x10w94by x1qhh985 x14e42zd x9f619 x1ypdohk xt0psk2 x3ct3a4 xdj266r x14z9mp xat24cr x1lziwak xexx8yu xyri2b x18d9i69 x1c1uobl x16tdsg8 x1hl2dhg xggy1nq x1a2a7pz xkrqix3 x1sur9pj xzsf02u x1pd3egz")]'
            )
            href = tag_name.get_attribute("href")
            name = tag_name.text.strip()

            if not href or not name:
                continue

            group_url = href.split("?")[0]


            description_element = element.find_element(By.XPATH, './/span[contains(@class, "x1lliihq x6ikm8r x10wlt62 x1n2onr6")]')
            description_text = description_element.text.strip()
            group_info = parse_group_info(description_text)

            now = datetime.now(timezone.utc).isoformat()
            groups[group_url] = {
                "name": name,
                "url": group_url,
                "members": group_info["member_count"],
                "is_public": group_info["is_public"],
                "posts_per_day": group_info["posts_per_day"],
                "crawl_started_at": now,
                "crawl_updated_at": now
            }
        except Exception:

            import traceback
            print("Lỗi khi trích xuất thông tin Group:")
            traceback.print_exc()
            continue

    return list(groups.values())

def scroll_page(driver, limit=10):

    previous_height = 0

    for _ in range(limit):

        driver.execute_script(
            "window.scrollTo(0, document.body.scrollHeight);"
        )

        time.sleep(2)

        current_height = driver.execute_script(
            "return document.body.scrollHeight"
        )

        if current_height == previous_height:
            break

        previous_height = current_height

def get_info_group(driver, group_url):
    driver.get(group_url)
    sleep(3)  # Đợi trang tải xong
    scroll_page(driver)  # Cuộn trang để tải thêm thông tin nếu cần


    groups = driver.find_elements(
        By.XPATH,
        "//div[contains(@class, 'x1y1aw1k')]"
    )

    group_data = []

    for group in groups:
        try:
            name_element = group.find_element(
                By.XPATH,
                ".//span[contains(@class, 'x1lliihq')]"
            )
            name = name_element.text

            url_element = group.find_element(
                By.XPATH,
                ".//a[contains(@href, '/groups/')]"
            )
            url = url_element.get_attribute("href")

            info_element = group.find_element(
                By.XPATH,
                ".//div[contains(@class, 'x1iorvi4')]"
            )
            info_text = info_element.text

            group_data.append({
                "name": name,
                "url": url,
                "info_text": info_text
            })

        except Exception:
            continue

    return group_data