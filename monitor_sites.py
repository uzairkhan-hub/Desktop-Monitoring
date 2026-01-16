import time
import os
import csv
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# -----------------------------
# Folders
# -----------------------------
os.makedirs("screenshots", exist_ok=True)
os.makedirs("logs", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# -----------------------------
# Config
# -----------------------------
WORKING_HTTP_CODES = [200, 301, 302]

EXPIRED_KEYWORDS = [
    "domain expired",
    "this domain has expired",
    "renew your domain",
    "domain is for sale",
    "parked domain",
    "buy this domain",
    "hosting expired",
    "account suspended",
    "website suspended",
    "site suspended",
    "default web page",
    "coming soon",
    "under construction"
]

# -----------------------------
# Load websites
# -----------------------------
with open("websites.txt", "r", encoding="utf-8") as f:
    WEBSITES = [line.strip() for line in f if line.strip()]

# -----------------------------
# Helpers
# -----------------------------
def log_result(msg):
    with open("logs/results.log", "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def safe_filename(url):
    return url.replace("https://", "").replace("http://", "").replace("/", "_")

def detect_fake_working_page(page):
    content = page.content().lower()
    for keyword in EXPIRED_KEYWORDS:
        if keyword in content:
            return keyword
    return None

def slow_scroll(page):
    height = page.evaluate("document.body.scrollHeight")
    pos = 0
    while pos < height:
        page.evaluate(f"window.scrollTo(0, {pos});")
        time.sleep(0.5)
        pos += 300
    page.evaluate("window.scrollTo(0, 0);")

# -----------------------------
# Main
# -----------------------------
def main():
    report_path = f"reports/website_test_report.csv"
    today = datetime.now().strftime("%Y-%m-%d")

    with open(report_path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "Sr No",
            "Website Link",
            "Comments",
            "Attachment",
            "Test Date"
        ])

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1366, "height": 768})

            for idx, site in enumerate(WEBSITES, start=1):
                page = context.new_page()
                comment = ""
                http_status = None

                screenshot_name = safe_filename(site) + ".png"
                screenshot_path = f"screenshots/{screenshot_name}"

                try:
                    response = page.goto(
                        site,
                        timeout=60000,
                        wait_until="domcontentloaded"
                    )

                    if response:
                        http_status = response.status

                    page.wait_for_load_state("networkidle", timeout=60000)
                    time.sleep(3)

                    slow_scroll(page)
                    time.sleep(1)

                    # Always take screenshot
                    page.screenshot(path=screenshot_path, full_page=True)

                    # ---- Decision Logic ----
                    if http_status not in WORKING_HTTP_CODES:
                        comment = f"Not working (HTTP {http_status})"
                    else:
                        fake_reason = detect_fake_working_page(page)
                        if fake_reason:
                            comment = f"Not working (Domain issue: {fake_reason})"
                        else:
                            comment = "Working"

                except PlaywrightTimeoutError:
                    comment = "Not working (Page load timeout)"
                    page.screenshot(path=screenshot_path, full_page=True)

                except Exception as e:
                    comment = f"Not working (Site not reachable)"
                    try:
                        page.screenshot(path=screenshot_path, full_page=True)
                    except:
                        pass

                finally:
                    page.close()

                writer.writerow([
                    idx,
                    site,
                    comment,
                    screenshot_path,
                    today
                ])

                log_result(f"{today} | {site} | {comment}")
                print(f"[{idx}] {site} → {comment}")

            browser.close()

    print("\n✅ Testing completed")
    print(f"📄 Report generated: {report_path}")

# -----------------------------
# Entry
# -----------------------------
if __name__ == "__main__":
    main()
