import asyncio
import json
import random
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

# Real Chrome user-agent strings (Chrome 120 on Windows 10)
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.109 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.130 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.199 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.216 Safari/537.36"
]


async def scrape_category(page, url, category_label):
    """Scrape a single category page from H&M."""
    try:
        # Apply stealth mode
        await Stealth().apply_stealth_async(page)
        
        # Set random user-agent
        user_agent = random.choice(USER_AGENTS)
        await page.set_extra_http_headers({"User-Agent": user_agent})
        
        # Navigate to URL
        await page.goto(url, wait_until="networkidle", timeout=60000)
        
        # Dismiss cookie consent popup if present
        try:
            cookie_button = await page.query_selector("#onetrust-accept-btn-handler")
            if cookie_button:
                await cookie_button.click()
                await page.wait_for_timeout(1000)
        except Exception:
            pass  # Continue if cookie button not found
        
        # Random delay
        await page.wait_for_timeout(random.randint(2000, 4000))
        
        # Scroll to trigger lazy-loaded images
        for i in range(6):
            await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {(i + 1) / 6})")
            await page.wait_for_timeout(1000)
        
        # Wait for product grid
        await page.wait_for_selector("li.product-item", timeout=15000)
        
        # Select all product elements
        product_elements = await page.query_selector_all("li.product-item")
        
        products = []
        for element in product_elements:
            try:
                # Extract name
                name_elem = await element.query_selector("h3.item-heading a")
                name = (await name_elem.text_content()).strip() if name_elem else "Unknown"
                
                # Extract price
                price_elem = await element.query_selector("span.price")
                price = (await price_elem.text_content()).strip() if price_elem else "N/A"
                
                # Extract image URL (prefer data-src for lazy-loaded images)
                img_elem = await element.query_selector("img")
                image_url = ""
                if img_elem:
                    image_url = await img_elem.get_attribute("data-src") or await img_elem.get_attribute("src") or ""
                
                # Extract color
                color_elem = await element.query_selector("span.swatch-namer")
                color = (await color_elem.text_content()).strip() if color_elem else "Unknown"
                
                # Extract product URL
                link_elem = await element.query_selector("h3.item-heading a")
                product_url = await link_elem.get_attribute("href") if link_elem else ""
                if product_url.startswith("/"):
                    product_url = f"https://www2.hm.com{product_url}"
                
                products.append({
                    "name": name,
                    "price": price,
                    "image_url": image_url,
                    "color": color,
                    "product_url": product_url,
                    "category": category_label,
                    "source": "H&M"
                })
            except Exception as e:
                print(f"Error extracting product: {e}")
                continue
        
        return products
        
    except Exception as e:
        print(f"Error scraping category {url}: {e}")
        return []


async def main():
    """Main scraping function."""
    async with async_playwright() as p:
        # Launch browser
        browser = await p.chromium.launch(headless=False, slow_mo=50)
        context = await browser.new_context(viewport={"width": 1366, "height": 768})
        page = await context.new_page()
        
        # Scrape t-shirts
        print("Scraping H&M t-shirts...")
        tshirts = await scrape_category(
            page,
            "https://www2.hm.com/en_in/men/products/t-shirts-and-tops.html",
            "tops"
        )
        
        # Random delay between categories
        await page.wait_for_timeout(random.randint(3000, 6000))
        
        # Scrape trousers
        print("Scraping H&M trousers...")
        trousers = await scrape_category(
            page,
            "https://www2.hm.com/en_in/men/products/trousers.html",
            "bottoms"
        )
        
        # Combine all products
        all_products = tshirts + trousers
        
        # Read existing products if file exists
        products_file = Path("data/products.json")
        existing_products = []
        if products_file.exists():
            with open(products_file, "r", encoding="utf-8") as f:
                existing_products = json.load(f)
        
        # Merge and deduplicate by product_url
        combined = existing_products + all_products
        seen_urls = set()
        deduplicated = []
        for product in combined:
            if product["product_url"] not in seen_urls:
                seen_urls.add(product["product_url"])
                deduplicated.append(product)
        
        # Write back to file
        products_file.parent.mkdir(parents=True, exist_ok=True)
        with open(products_file, "w", encoding="utf-8") as f:
            json.dump(deduplicated, f, indent=2, ensure_ascii=False)
        
        print(f"Total products saved: {len(deduplicated)}")
        
        # Close browser
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
