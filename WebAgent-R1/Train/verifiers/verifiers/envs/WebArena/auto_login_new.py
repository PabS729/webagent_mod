"""Script to automatically login each website"""
import argparse
import glob
import os
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path
from typing import List

from playwright.sync_api import sync_playwright
from browser_env.env_config import ACCOUNTS

DATASET = os.environ["DATASET"]
if DATASET == "webarena":
    from browser_env.env_config import (
        GITLAB,
        REDDIT,
        SHOPPING,
        SHOPPING_ADMIN,
    )
    SITES = ["gitlab", "shopping", "shopping_admin", "reddit"]
    URLS = [
        f"{GITLAB}/-/profile",
        f"{SHOPPING}/wishlist/",
        f"{SHOPPING_ADMIN}/dashboard",
        f"{REDDIT}/user/{ACCOUNTS['reddit']['username']}/account",
    ]
    EXACT_MATCH = [True, True, True, True]
    KEYWORDS = ["", "", "Dashboard", "Delete"]

elif DATASET == "visualwebarena":
    from browser_env.env_config import (
        CLASSIFIEDS,
        REDDIT,
        SHOPPING,
    )
    SITES = ["shopping", "reddit", "classifieds"]
    URLS = [
        f"{SHOPPING}/wishlist/",
        f"{REDDIT}/user/{ACCOUNTS['reddit']['username']}/account",
        f"{CLASSIFIEDS}/index.php?page=user&action=items",
    ]
    EXACT_MATCH = [True, True, True]
    KEYWORDS = ["", "Delete", "My listings"]
else:
    raise ValueError(f"Dataset not implemented: {DATASET}")

HEADLESS = True
SLOW_MO = 0

assert len(SITES) == len(URLS) == len(EXACT_MATCH) == len(KEYWORDS)

# ========== 线程安全：上下文由主线程传入，每个任务只 new_page() ==========
def is_expired(storage_state: Path, url: str, keyword: str, url_exact: bool = True) -> bool:
    from playwright.sync_api import sync_playwright
    if not storage_state.exists():
        return True
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, slow_mo=SLOW_MO)
        context = browser.new_context(storage_state=storage_state)
        page = context.new_page()
        try:
            page.goto(url)
            time.sleep(1)
            d_url = page.url
            content = page.content()
        finally:
            browser.close()

    if keyword:
        return keyword not in content
    else:
        return (d_url != url) if url_exact else (url not in d_url)

def renew_comb(comb: List[str], auth_folder: str) -> None:
    """Renew auth cookies for a site combination."""
    from playwright.sync_api import sync_playwright   # 子线程里再 import
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=HEADLESS,
            args=["--disable-dev-shm-usage", "--no-sandbox", "--disable-ipv6"]
        )
        page = browser.new_page()
        try:
            if "shopping" in comb:
                print("opening pages for login", SHOPPING)
                username = ACCOUNTS["shopping"]["username"]
                password = ACCOUNTS["shopping"]["password"]
                page.goto(f"{SHOPPING}/customer/account/login/")
                page.get_by_label("Email", exact=True).fill(username)
                page.get_by_label("Password", exact=True).fill(password)
                page.get_by_role("button", name="Sign In").click()

            if "reddit" in comb:
                print("opening pages for login", REDDIT)
                username = ACCOUNTS["reddit"]["username"]
                password = ACCOUNTS["reddit"]["password"]
                page.goto(f"{REDDIT}/login")
                page.get_by_label("Username").fill(username)
                page.get_by_label("Password").fill(password)
                page.get_by_role("button", name="Log in").click()

            if "classifieds" in comb:
                print("opening pages for login", CLASSIFIEDS)
                username = ACCOUNTS["classifieds"]["username"]
                password = ACCOUNTS["classifieds"]["password"]
                page.goto(f"{CLASSIFIEDS}/index.php?page=login")
                page.locator("#email").fill(username)
                page.locator("#password").fill(password)
                page.get_by_role("button", name="Log in").click()

            if "shopping_admin" in comb:
                print("opening pages for login", SHOPPING_ADMIN)
                username = ACCOUNTS["shopping_admin"]["username"]
                password = ACCOUNTS["shopping_admin"]["password"]
                page.goto(f"{SHOPPING_ADMIN}")
                page.get_by_placeholder("user name").fill(username)
                page.get_by_placeholder("password").fill(password)
                page.get_by_role("button", name="Sign in").click()

            if "gitlab" in comb:
                print("opening pages for login", GITLAB)
                username = ACCOUNTS["gitlab"]["username"]
                password = ACCOUNTS["gitlab"]["password"]
                page.goto(f"{GITLAB}/users/sign_in")
                page.get_by_test_id("username-field").click()
                page.get_by_test_id("username-field").fill(username)
                page.get_by_test_id("username-field").press("Tab")
                page.get_by_test_id("password-field").fill(password)
                page.get_by_test_id("sign-in-button").click()

            context.storage_state(path=f"{auth_folder}/{'.'.join(comb)}_state.json")
        finally:
            page.close()

def get_site_comb_from_filepath(file_path: str) -> List[str]:
    return os.path.basename(file_path).rsplit("_", 1)[0].split(".")

# ==================== 主线程持有上下文 ====================
def main(auth_folder: str = "./.auth") -> None:
    os.makedirs(auth_folder, exist_ok=True)
    pairs = [sorted(pair) for pair in combinations(SITES, 2)
             if not ("reddit" in pair and {"shopping", "shopping_admin"} & set(pair))]

    with ThreadPoolExecutor(max_workers=4) as executor:   # 并发度随意
        # 1. renew
        futures = [executor.submit(renew_comb, sites, auth_folder)
                   for sites in pairs + [[s] for s in SITES]]
        for f in futures:
            f.result()

        # 2. 过期检查
        cookie_files = list(Path(auth_folder).glob("*.json"))
        futures = []
        for c_file in cookie_files:
            comb = get_site_comb_from_filepath(str(c_file))
            for cur_site in comb:
                url = URLS[SITES.index(cur_site)]
                keyword = KEYWORDS[SITES.index(cur_site)]
                match = EXACT_MATCH[SITES.index(cur_site)]
                futures.append(
                    executor.submit(is_expired, c_file, url, keyword, match)
                )

        for f, cf in zip(futures, cookie_files):
            assert not f.result(), f"Cookie {cf} expired."

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--site_list", nargs="+", default=[])
    parser.add_argument("--auth_folder", type=str, default="./.auth")
    args = parser.parse_args()
    if args.site_list:
        # 单站点调试也走主线程，不池化
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=HEADLESS, args=["--no-sandbox", "--disable-ipv6"])
            ctx = browser.new_context()
            renew_comb(args.site_list, args.auth_folder, ctx)
            browser.close()
    else:
        main()