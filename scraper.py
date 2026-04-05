"""
scraper.py
----------
Fetches raw product data from Mahally.com via Selenium.
Extracts from Algolia InstantSearch JSON embedded in each page.
Outputs: salla_raw.csv

No scoring logic. Clean separation of concerns.
Run scorer.py separately to apply the AI readiness model.

Usage:
  python scraper.py               # scrape all categories
  python scraper.py fashion       # scrape one category
  python scraper.py --cached      # reprocess saved HTML files
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import re
import json
import time
import random
import sys

OUTPUT = "salla_raw.csv"

CATEGORIES = {
    "electronics": "https://mahally.com/browse/%D8%A5%D9%84%D9%83%D8%AA%D8%B1%D9%88%D9%86%D9%8A%D8%A7%D8%AA-%D9%88%D8%A3%D8%AC%D9%87%D8%B2%D8%A9/",
    "fashion":     "https://mahally.com/browse/%D8%A3%D8%B2%D9%8A%D8%A7%D8%A1/",
    "food":        "https://mahally.com/browse/%D8%A3%D9%83%D9%84-%D9%88%D9%85%D8%B4%D8%B1%D9%88%D8%A8%D8%A7%D8%AA/",
    "beauty":      "https://mahally.com/browse/%D8%AC%D9%85%D8%A7%D9%84-%D9%88%D8%B9%D9%86%D8%A7%D9%8A%D8%A9/",
    "home":        "https://mahally.com/browse/%D8%A7%D9%84%D9%85%D9%86%D8%B2%D9%84-%D9%88%D8%A7%D9%84%D8%AD%D8%AF%D9%8A%D9%82%D8%A9/",
}


# ─────────────────────────────────────────────
# EXTRACT ALGOLIA JSON FROM HTML
# ─────────────────────────────────────────────
def extract_hits(html):
    match = re.search(
        r'window\[Symbol\.for\("InstantSearchInitialResults"\)\]\s*=\s*(\{.*?\});\s*\n',
        html, re.DOTALL
    )
    if not match:
        match = re.search(
            r'InstantSearchInitialResults"\)\]\s*=\s*(\{.{100,})',
            html, re.DOTALL
        )
    if not match:
        return []
    raw = match.group(1)
    hits_match = re.search(r'"hits"\s*:\s*(\[.*?\])\s*,\s*"nb', raw, re.DOTALL)
    if not hits_match:
        return []
    try:
        return json.loads(hits_match.group(1))
    except:
        return []


# ─────────────────────────────────────────────
# PARSE A SINGLE HIT INTO A FLAT ROW
# Raw data only — no scoring
# ─────────────────────────────────────────────
def parse_hit(hit, category):
    name_ar    = (hit.get("name") or {}).get("ar", "") or ""
    name_en    = (hit.get("name") or {}).get("en", "") or ""
    desc_ar    = (hit.get("description") or {}).get("ar", "") or ""
    desc_clean = re.sub(r'<[^>]+>', '', desc_ar)

    try:
        price = hit.get("price", {}).get("SA", {}).get("SAR", 0)
    except:
        price = 0

    brand    = (hit.get("brand_name") or {}).get("ar", "") or ""
    city_en  = (hit.get("city") or {}).get("name", {}).get("en", "") or ""
    cat_lvl0 = (hit.get("categories") or {}).get("lvl0", "") or ""
    cat_lvl1 = (hit.get("categories") or {}).get("lvl1", "") or ""
    payment  = " | ".join(hit.get("payment_options", []))

    return {
        "product_id":        hit.get("objectID", ""),
        "category":          category,
        "name_ar":           name_ar,
        "name_en":           name_en,
        "description_ar":    desc_clean[:500],
        "price_SAR":         price,
        "rating":            hit.get("rating", 0),
        "rating_count":      hit.get("rating_count", 0),
        "has_description":   hit.get("has_description", 0),
        "has_options":       hit.get("has_options", False),
        "images_count":      hit.get("images_count", 0),
        "brand":             brand,
        "city_en":           city_en,
        "category_lvl0":     cat_lvl0,
        "category_lvl1":     cat_lvl1,
        "payment_options":   payment,
        "has_installment":   hit.get("has_installment", 0),
        "discount_pct":      hit.get("discount_percentage", 0),
        "store_trust_score": hit.get("store_trust_score", 0),
        "made_in_ksa":       (hit.get("store_features") or {}).get("made_in_ksa", False),
    }


# ─────────────────────────────────────────────
# CHROME DRIVER
# ─────────────────────────────────────────────
def create_driver(headless=True):
    options = Options()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    driver  = webdriver.Chrome(service=service, options=options)
    driver.execute_script(
        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    )
    return driver


def scroll_to_load(driver, scrolls=5):
    for _ in range(scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2.5)


# ─────────────────────────────────────────────
# SCRAPE ONE CATEGORY
# ─────────────────────────────────────────────
def scrape_category(category_name, url):
    print(f"\n{'='*45}")
    print(f"Category: {category_name}")

    for headless in [True, False]:
        mode   = "headless" if headless else "visible"
        driver = create_driver(headless=headless)
        print(f"  [{mode}] Loading...")

        try:
            driver.set_page_load_timeout(45)
            driver.get(url)
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            time.sleep(6)
            scroll_to_load(driver, scrolls=4)

            html = driver.page_source
            with open(f"raw_{category_name}.html", "w", encoding="utf-8") as f:
                f.write(html)

            hits = extract_hits(html)
            print(f"  Products found: {len(hits)}")

            if hits:
                products = [parse_hit(h, category_name) for h in hits]
                for p in products[:2]:
                    print(f"  → {p['name_ar'][:50]}")
                return products

        except Exception as e:
            print(f"  Error: {str(e)[:100]}")
        finally:
            driver.quit()

        time.sleep(5)

    print(f"  Failed: {category_name}")
    return []


# ─────────────────────────────────────────────
# SAVE
# ─────────────────────────────────────────────
def save(all_products):
    if not all_products:
        print("\nNo products to save.")
        return

    df = pd.DataFrame(all_products).drop_duplicates(subset=["product_id"])

    # Merge with existing if present
    try:
        existing = pd.read_csv(OUTPUT, encoding="utf-8-sig")
        df = pd.concat([existing, df]).drop_duplicates(subset=["product_id"])
        print(f"\nMerged with existing. Total: {len(df)} products")
    except FileNotFoundError:
        print(f"\nNew dataset: {len(df)} products")

    df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")
    print(f"Saved: {OUTPUT}")
    print(f"Columns: {list(df.columns)}")
    print("\nNext step: run scorer.py to apply AI readiness model")


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
def main():
    use_cached = "--cached" in sys.argv
    args       = [a for a in sys.argv[1:] if not a.startswith("--")]
    target     = args[0] if args else None

    if use_cached:
        print("Mode: reprocessing cached HTML files\n")
        all_products = []
        cats = {target: CATEGORIES[target]} if (target and target in CATEGORIES) else CATEGORIES
        for cat_name in cats:
            try:
                with open(f"raw_{cat_name}.html", encoding="utf-8") as f:
                    html = f.read()
                hits = extract_hits(html)
                print(f"{cat_name}: {len(hits)} products")
                all_products.extend([parse_hit(h, cat_name) for h in hits])
            except FileNotFoundError:
                print(f"{cat_name}: no cached HTML file found")
        save(all_products)
        return

    cats = {target: CATEGORIES[target]} if (target and target in CATEGORIES) else CATEGORIES
    print(f"Scraping: {', '.join(cats.keys())}\n")

    all_products = []
    for i, (cat_name, cat_url) in enumerate(cats.items()):
        products = scrape_category(cat_name, cat_url)
        all_products.extend(products)
        if i < len(cats) - 1:
            wait = random.uniform(6, 10)
            print(f"\nWaiting {wait:.0f}s...")
            time.sleep(wait)

    save(all_products)


if __name__ == "__main__":
    main()
