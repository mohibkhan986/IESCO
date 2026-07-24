import os
from contextlib import contextmanager

from patchright.sync_api import sync_playwright

LOGIN_URL = "https://pmdnmcc.net/websites/Login.aspx"
REALTIME_URL = "https://pmdnmcc.net/websites/RealTimeData.aspx"

USERNAME = "rnd_pmd"
PASSWORD = "rnd@isb"


def _base_dir(base_dir=None):
    if base_dir is not None:
        return base_dir
    if "RAILWAY_ENVIRONMENT" in os.environ:
        return "/app/data/"
    return os.path.join("E:\\Synop_work", "data")


@contextmanager
def synop_session(headless=False):
    """Open a logged-in browser session against pmdnmcc.net.

    Cloudflare here only lets a real (non-headless) browser through, so on a
    Linux server this must run under a virtual display, e.g.:
        xvfb-run -a python your_script.py
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()
        page = context.new_page()
        try:
            page.goto(LOGIN_URL, timeout=30000)
            page.wait_for_timeout(3000)
            if "Just a moment" in page.title():
                page.wait_for_timeout(5000)

            page.fill("#ContentPlaceHolder2_txtbox_usrename", USERNAME)
            page.fill("#ContentPlaceHolder2_txtbox_pwd", PASSWORD)
            page.click("#ContentPlaceHolder2_login_button")
            page.wait_for_load_state("networkidle", timeout=30000)

            if "Login.aspx" in page.url:
                raise RuntimeError(f"Login failed; still on {page.url}")

            yield page
        finally:
            browser.close()


def download_file(date_time_string, base_dir=None, page=None):
    """Download SYNOP data for date_time_string (format: YYYYMMDDHH).

    If `page` is given, it must be an already logged-in Page from
    synop_session() — lets callers reuse one browser/session across many
    downloads instead of logging in for each one. Otherwise a one-off
    session is created and closed automatically.
    """
    if page is None:
        with synop_session() as new_page:
            return _download_with_page(new_page, date_time_string, base_dir)
    return _download_with_page(page, date_time_string, base_dir)


def _download_with_page(page, date_time_string, base_dir):
    synop_dir = os.path.join(_base_dir(base_dir), "Synop")
    os.makedirs(synop_dir, exist_ok=True)
    filename = os.path.join(synop_dir, f"{date_time_string}syn.txt")

    year = date_time_string[:4]
    month = date_time_string[4:6]
    day = date_time_string[6:8]
    hour = date_time_string[8:]

    formatted_date = f"{day}/{month}/{year}"
    formatted_time = hour + "00"

    page.goto(REALTIME_URL, timeout=30000)
    page.wait_for_timeout(1500)

    try:
        page.select_option("#ContentPlaceHolder2_SynopDataList", formatted_date)
    except Exception:
        print(f"⚠️ Date {formatted_date} not available in dropdown (likely too old). File not saved.")
        return False

    page.select_option("#ContentPlaceHolder2_SynopTime", formatted_time)
    page.click("#ContentPlaceHolder2_SynopBtn")
    page.wait_for_load_state("networkidle", timeout=30000)
    page.wait_for_timeout(1500)

    if "error.aspx" in page.url or "RealTimeData.aspx" not in page.url:
        print(f"⚠️ No SYNOP data found for {date_time_string}. File not saved.")
        return False

    text = page.inner_text("body").strip()
    if not text or "is not found" in text.lower():
        print(f"⚠️ No SYNOP data found for {date_time_string}. File not saved.")
        return False

    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"✅ Data saved to {filename}")
    return True


if __name__ == "__main__":
    # Single download:
     download_file("2026072006")

    # Batch example (one login, many downloads):
    # a = ["00", "03", "06", "09", "12", "15", "18", "21"]
    # b = ["07", "08", "09", "10", "11", "12", "13", "14", "15", "16", "17"]
    # with synop_session() as page:
    #     for x in b:
    #         for y in a:
    #             download_file(f"202502{x}{y}", page=page)
