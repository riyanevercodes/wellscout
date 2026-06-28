import asyncio
from typing import List, Dict, Any

from playwright.async_api import async_playwright

class JobScraper:
    """Scrape LinkedIn job listings using Playwright.

    Steps:
    1. Navigate to the LinkedIn AI engineer intern search page.
    2. Wait 8 seconds for the page to load.
    3. Try four possible selectors, print how many elements each finds, and pick the one with the most results.
    4. Take a screenshot as ``debug.png``.
    5. Extract job cards (title, company, url, location) from the chosen selector.
    6. Print how many jobs were extracted.
    7. Yield up to ``limit`` jobs.
    """

    MAX_JOBS = 20

    async def _choose_selector(self, page) -> str:
        selectors = [
            "ul.jobs-search-results__list li",
            ".job-card-container",
            ".base-card",
            "div[data-job-id]",
        ]
        counts = {}
        for sel in selectors:
            try:
                elems = await page.query_selector_all(sel)
                cnt = len(elems)
                counts[sel] = cnt
                print(f"Selector '{sel}' found {cnt} elements")
            except Exception:
                counts[sel] = 0
                print(f"Selector '{sel}' caused an error and is ignored")
        # Pick selector with the highest count (fallback to first selector)
        best = max(counts, key=counts.get)
        print(f"Using selector '{best}' for job extraction")
        return best

    async def _extract_jobs(self, page, base_selector: str) -> List[Dict[str, Any]]:
        job_cards = await page.query_selector_all(base_selector)
        jobs: List[Dict[str, Any]] = []
        for card in job_cards[: self.MAX_JOBS]:
            # Title and URL
            title = ""
            url = ""
            try:
                title_el = await card.query_selector("a")
                if title_el:
                    title = (await title_el.inner_text()).strip()
                    url = await title_el.get_attribute("href") or ""
            except Exception:
                pass
            # Company name
            company = ""
            try:
                comp_el = await card.query_selector("span[data-test-company-name], .job-card-container__company-name")
                if comp_el:
                    company = (await comp_el.inner_text()).strip()
            except Exception:
                pass
            # Location
            location = ""
            try:
                loc_el = await card.query_selector("span[data-test-location], .job-card-container__metadata-item")
                if loc_el:
                    location = (await loc_el.inner_text()).strip()
            except Exception:
                pass
            description = f"{title} at {company}. {location}"
            jobs.append({"title": title, "company": company, "url": url, "location": location, "description": description})
        return jobs

    async def iter_jobs(self, limit: int = MAX_JOBS):
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                channel="chrome",
                headless=False,
                slow_mo=50,
                args=["--disable-blink-features=AutomationControlled"],
            )
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            await page.goto(
                "https://www.linkedin.com/jobs/search/?keywords=AI%20engineer%20intern&location=India&f_TPR=r604800"
            )
            # Wait for the page to load fully (8 seconds)
            await asyncio.sleep(8)
            # Screenshot for debugging
            await page.screenshot(path="debug.png")
            # Choose the best selector dynamically
            best_selector = await self._choose_selector(page)
            jobs = await self._extract_jobs(page, best_selector)
            print(f"Extracted {len(jobs)} jobs")
            for job in jobs[:limit]:
                yield job
            await browser.close()

if __name__ == "__main__":
    async def main():
        scraper = JobScraper()
        async for job in scraper.iter_jobs():
            print(job)
    asyncio.run(main())
