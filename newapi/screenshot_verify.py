import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})

        urls_to_try = [
            "http://127.0.0.1:3000",
            "http://127.0.0.1:3000",
            "http://localhost:3000",
        ]

        page_loaded = False
        for url in urls_to_try:
            try:
                print(f"Trying {url} ...")
                await page.goto(url, timeout=30000, wait_until="networkidle")
                page_loaded = True
                print(f"Successfully loaded: {url}")
                break
            except Exception as e:
                print(f"Failed with {url}: {e}")
                continue

        if not page_loaded:
            print("All URLs failed. Taking error screenshot.")
            await page.screenshot(path="税金底稿自动填报/newapi/screenshot_error.png")
            await browser.close()
            return

        await asyncio.sleep(3)
        await page.screenshot(path="税金底稿自动填报/newapi/screenshot_home.png", full_page=False)
        print("Screenshot 1: Home page saved")

        await page.screenshot(path="税金底稿自动填报/newapi/screenshot_home_full.png", full_page=True)
        print("Screenshot 2: Home page (full) saved")

        try:
            login_btn = page.locator('text=登录').first
            if await login_btn.count() > 0:
                await login_btn.click()
                await asyncio.sleep(2)
                await page.screenshot(path="税金底稿自动填报/newapi/screenshot_login.png")
                print("Screenshot 3: Login page saved")
        except Exception:
            pass

        title = await page.title()
        url = page.url
        print(f"Page title: {title}")
        print(f"Page URL: {url}")

        await browser.close()
        print("Done!")

asyncio.run(main())
