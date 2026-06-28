import asyncio
import os
import json
from pathlib import Path

from playwright.async_api import async_playwright, Page
from rich.console import Console
from rich.prompt import Prompt
from rich.progress import Progress, SpinnerColumn, TextColumn

from storage import load_applicant_info

class FormFiller:
    """Fills job application forms on Wellfound using Playwright.

    - Opens the job URL (visible browser).
    - Clicks the Apply button.
    - Fills known fields (name, email, phone, linkedin, github, portfolio).
    - For any other textarea/input marked as free‑text, asks Groq for a short answer.
    - Types with a small per‑character delay so the user can watch.
    - Does **not** click the final Submit button.
    """

    def __init__(self, applicant_info: dict):
        self.applicant = applicant_info or {}
        self.console = Console()
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not set in environment.")
        from groq import Groq
        self.groq_client = Groq(api_key=api_key)

    async def _answer_question(self, question: str, resume: str) -> str:
        prompt = (
            f"You are a helpful assistant. Answer the following job application question briefly (3‑4 sentences) using the provided resume.\n"
            f"Resume: {resume}\n"
            f"Question: {question}\n"
        )
        try:
            response = self.groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error generating answer: {e}"

    async def _fill_field(self, page: Page, selector: str, value: str) -> None:
        try:
            await page.wait_for_selector(selector, timeout=3000)
            # Clear any existing content
            await page.fill(selector, "")
            await page.type(selector, value, delay=50)  # slow typing
        except Exception:
            # If we cannot find the field, silently skip as per spec
            pass

    async def fill_job_form(self, job: dict) -> None:
        """Open the job page, click Apply, fill fields, and stop before submission."""
        resume_text = ''
        try:
            from storage import read_resume
            resume_text = read_resume()
        except Exception:
            resume_text = ''
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False)
            context = await browser.new_context()
            page = await context.new_page()
            await page.goto(job["url"])
            # Click the Apply button – try common selectors
            for btn_selector in ["text=Apply", "button:has-text('Apply')", "[data-test-id='apply-button']"]:
                try:
                    await page.click(btn_selector, timeout=3000)
                    break
                except Exception:
                    continue
            # Fill standard fields
            field_map = {
                "name": self.applicant.get("name"),
                "email": self.applicant.get("email"),
                "phone": self.applicant.get("phone"),
                "linkedin": self.applicant.get("linkedin"),
                "github": self.applicant.get("github"),
                "portfolio": self.applicant.get("portfolio"),
            }
            for key, val in field_map.items():
                if not val:
                    continue
                # Try to locate by name, placeholder or label text
                selector_options = [
                    f"input[name='{key}']",
                    f"input[placeholder*='{key}']",
                    f"textarea[name='{key}']",
                    f"textarea[placeholder*='{key}']",
                ]
                for sel in selector_options:
                    await self._fill_field(page, sel, val)
            # Detect any remaining textareas that are likely free‑text questions
            textareas = await page.query_selector_all("textarea")
            for ta in textareas:
                # Skip if already filled (has a value)
                existing = await ta.input_value()
                if existing.strip():
                    continue
                # Attempt to get the associated label or placeholder as the question
                label = await ta.get_attribute("placeholder")
                if not label:
                    # Try to find a preceding label element
                    try:
                        label_el = await ta.evaluate_handle("el => el.closest('label')")
                        if label_el:
                            label = await label_el.evaluate("el => el.innerText")
                    except Exception:
                        label = None
                question = label or "Please provide a brief answer."
                answer = await self._answer_question(question, resume_text)
                # Fill the textarea with the generated answer
                await self._fill_field(page, await ta.evaluate("el => el.getAttribute('name')"), answer)
            # Keep browser open for user to review; do not submit
            self.console.print(f"[green]Form filled for {job.get('title')} – {job.get('company')}[/green]")
            # Wait a short moment before closing to let user see final state (optional)
            await asyncio.sleep(2)
            await browser.close()

# Note: This implementation uses simple heuristics. Real job pages may require more robust selectors.
