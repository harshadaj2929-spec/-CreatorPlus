"""Capture live-site screenshots for the project report."""
import asyncio, os
from playwright.async_api import async_playwright

BASE = "https://creator-plus-beige.vercel.app"
OUT = os.path.join(os.path.dirname(__file__), "..", "report_assets")
PAGES = [
    ("/", "ss_dashboard.png"),
    ("/trends", "ss_trends.png"),
    ("/ai-studio", "ss_aistudio.png"),
    ("/toolkit", "ss_toolkit.png"),
    ("/planner", "ss_planner.png"),
    ("/calendar", "ss_calendar.png"),
    ("/audience", "ss_audience.png"),
    ("/settings", "ss_settings.png"),
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        for route, fname in PAGES:
            try:
                await page.goto(BASE + route, wait_until="networkidle", timeout=45000)
                await page.wait_for_timeout(1500)
                await page.screenshot(path=os.path.join(OUT, fname), full_page=False)
                print("shot", route)
            except Exception as e:
                print("FAIL", route, e)
        print("console errors:", errors[:10])
        await browser.close()

asyncio.run(main())
