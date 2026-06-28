# Wellscout Jobs Auto‑Applier

## Overview

This project automates the discovery of job listings on **LinkedIn** (formerly Wellfound) and scores each job against a supplied résumé using the **Groq** LLM API. The tool then fills out the application form with generated answers, stopping short of submission for user review.

## Tech Stack
- **Python 3.11**
- **Playwright** – headless browser automation
- **Groq API** – LLM for scoring and answer generation
- **Rich** – colourful console output
- **dotenv** – environment variable handling

## Setup
1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/wellscout-jobs-auto-applier.git
   cd wellscout-jobs-auto-applier
   ```
2. **Create a virtual environment** (optional but recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate   # on Windows: venv\Scripts\activate
   ```
3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure environment variables**
   - Copy the example file:
     ```bash
     cp .env.example .env
     ```
   - Add your **GROQ_API_KEY** inside `.env`.
   - Ensure `.gitignore` already excludes `.env`.

## Usage
```bash
python main.py
```
The script will:
1. Open a browser window and navigate to the LinkedIn jobs search URL.
2. Wait for the page to load and optionally let you log in.
3. Scrape visible job cards, score each job, and display the results.
4. Open each job page, click *Apply*, and fill in the form fields using your résumé data.
5. Stop before final submission so you can review the populated form.

## Project Structure
- `scraper.py` – handles browsing, logging in, and extracting job cards.
- `scorer.py` – talks to Groq to produce a fit score.
- `filler.py` – fills out the application form.
- `storage.py` – utilities for loading résumé and applicant info.
- `results.json` / `seen_jobs.json` – persisted job data.
- `.gitignore` – excludes secrets and artefacts (`.env`, `debug.png`, `__pycache__/`, `*.pyc`).

## License
This project is licensed under the MIT License.
