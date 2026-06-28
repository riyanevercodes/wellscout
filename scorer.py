import os
import asyncio
from pathlib import Path
from groq import Groq
from dotenv import load_dotenv, find_dotenv
from typing import Tuple
# Load .env from project root (search upward)
load_dotenv(find_dotenv())
# RateLimitError import removed; using generic Exception handling

from storage import read_resume

class JobScorer:
    """Handles scoring a job description against the resume using Groq API."""

    def __init__(self, resume_text: str):
        # Load .env from possible locations (same dir or parent dir)
        from pathlib import Path
        env_paths = [
            Path(__file__).resolve().parent / '.env',
            Path(__file__).resolve().parents[1] / '.env',
        ]
        for env_path in env_paths:
            if env_path.is_file():
                for line in env_path.read_text().splitlines():
                    if line.startswith('GROQ_API_KEY'):
                        key = line.split('=', 1)[1].strip()
                        os.environ['GROQ_API_KEY'] = key
                        break
                break
        api_key = os.getenv('GROQ_API_KEY')
        

        self.client = Groq(api_key=api_key)
        self.resume = resume_text
        self._prompt_template = (
            "You are a job fit scorer. Given this resume and job description, "
            "rate the fit from 0 to 10. Reply ONLY in JSON format like this: "
            "{score: 7, reason: 'one sentence explanation'}. "
            "Resume: {resume}\nJob Description: {job_desc}"
        )

    async def _call_groq(self, job_desc: str) -> Tuple[int, str]:
        prompt = self._prompt_template.format(resume=self.resume, job_desc=job_desc)
        response = self.client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        # The content should be a JSON string; parse safely
        import json
        try:
            result = json.loads(response.choices[0].message.content.strip())
            score = int(result.get('score', 0))
            reason = result.get('reason', '')
        except Exception:
            score, reason = 0, "Parsing error"
        return score, reason

    async def score_job(self, job_desc: str) -> Tuple[int, str]:
        """Score a single job description. Retries once after 3s on failure."""
        try:
            return await self._call_groq(job_desc)
        except Exception as e:
            await asyncio.sleep(3)
            try:
                return await self._call_groq(job_desc)
            except Exception as e2:
                return 0, f"Error after retry: {e2}"

            return 0, f"Error: {e}"
