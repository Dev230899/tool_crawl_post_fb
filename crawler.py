import time
import urllib.parse
import undetected_chromedriver as uc

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


class FacebookCrawler:

    def __init__(self):
        options = uc.ChromeOptions()

        options.add_argument(
            "--user-data-dir=./chrome_profile"
        )
        options.add_argument("--profile-directory=Default")
        options.add_argument("--no-first-run")
        options.add_argument("--no-default-browser-check")
        options.add_argument("--disable-infobars")
        options.add_argument("--lang=vi-VN")
        options.add_argument("--window-size=1366,768")
        options.add_argument("--ozone-platform=x11")

        self.driver = uc.Chrome(
            options=options,
            use_subprocess=True,
            browser_executable_path="/usr/bin/google-chrome",
            headless=False,
            version_main=157,
        )

        self.wait = WebDriverWait(self.driver, 20)

    def open_facebook(self):
        self.driver.get("https://www.facebook.com")

        print("Hãy đăng nhập Facebook nếu cần.")

        input("Nhấn Enter sau khi đăng nhập xong...")

    def search_groups(self, keyword):

        encoded_keyword = urllib.parse.quote(keyword)

        url = (
            "https://www.facebook.com/search/groups/"
            f"?q={encoded_keyword}"
        )

        self.driver.get(url)

        time.sleep(5)

    def scroll_page(self, limit=20):

        previous_height = 0

        for _ in range(limit):

            self.driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);"
            )

            time.sleep(2)

            current_height = self.driver.execute_script(
                "return document.body.scrollHeight"
            )

            if current_height == previous_height:
                break

            previous_height = current_height


    def close(self):
        self.driver.quit()