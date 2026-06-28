import asyncio
import os
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
# pyrefly: ignore [missing-import]
from rich.table import Table
from rich.prompt import Prompt
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn

import sys, os
# Ensure the project root is in PYTHONPATH so sibling modules can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from storage import (
    read_resume,
    load_applicant_info,
    load_seen_jobs,
    save_seen_jobs,
    load_results,
    save_results,
    RESUME_PATH,
    APPLICANT_INFO_PATH,
    SEEN_JOBS_PATH,
    RESULTS_PATH,
)
# Import sibling modules using absolute imports (now reachable via added path)
from scraper import JobScraper
from scorer import JobScorer
from filler import FormFiller

MAX_JOBS = 20

console = Console()

async def phase1_scan_and_score():
    console.print(Panel("[bold cyan]Scanning & Scoring Jobs[/bold cyan]", title="WellScout"))
    # Ensure resume exists
    try:
        resume_text = read_resume()
    except FileNotFoundError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return []

    seen_jobs = load_seen_jobs() or []
    scraper = JobScraper()
    scorer = JobScorer(resume_text)

    new_jobs = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        transient=True,
    ) as progress:
        task = progress.add_task("Scraping jobs...", total=MAX_JOBS)
        async for job in scraper.iter_jobs(limit=MAX_JOBS):
            if job["url"] in seen_jobs:
                continue
            # Score job
            score, reason = await scorer.score_job(job["description"])
            job.update({"score": score, "reason": reason})
            new_jobs.append(job)
            progress.update(task, advance=1)
            if progress.tasks[0].completed >= MAX_JOBS:
                break
    # Save results
    all_results = (load_results() or []) + new_jobs
    save_results(all_results)
    # Update seen jobs list with full job objects
    seen_jobs.extend(new_jobs)
    save_seen_jobs(seen_jobs)
    return new_jobs

def phase2_user_pick(scored_jobs):
    # Filter >=5 and sort descending
    filtered = [j for j in scored_jobs if j["score"] >= 5]
    filtered.sort(key=lambda x: x["score"], reverse=True)
    if not filtered:
        console.print("[bold yellow]No jobs scored 5 or above.[/bold yellow]")
        return []
    table = Table(title="--- WELLSCOUT RESULTS ---", show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Job Title", min_width=30)
    table.add_column("Company", min_width=20)
    table.add_column("Score", justify="right")
    table.add_column("Reason", min_width=30)
    for idx, job in enumerate(filtered, 1):
        score = job["score"]
        score_style = "green" if score >= 8 else "yellow"
        table.add_row(str(idx), job["title"], job["company"], f"[{score_style}]{score}/10[/{score_style}]", job["reason"])
    console.print(table)
    user_input = Prompt.ask("Enter job numbers to apply (space separated), or press Enter to skip", default="")
    if not user_input.strip():
        console.print("No jobs selected. Run again anytime.")
        return []
    try:
        indices = {int(i) for i in user_input.split()}
    except ValueError:
        console.print("[bold red]Invalid input. Expected space separated numbers.[/bold red]")
        return []
    selected = [filtered[i-1] for i in indices if 1 <= i <= len(filtered)]
    return selected

async def phase3_fill_forms(selected_jobs):
    console.print(Panel("[bold cyan]📝 Filling Application Forms[/bold cyan]", title="WellScout"))
    applicant_info = load_applicant_info()
    filler = FormFiller(applicant_info)
    for job in selected_jobs:
        await filler.fill_job_form(job)
        console.print(f"[green]✓ Form filled for:[/green] {job['title']} — {job['company']}")
        proceed = Prompt.ask("Press Y to move to next job, or N to stop here", choices=["Y", "N"], default="Y")
        if proceed.upper() == "N":
            console.print("Stopped. You can submit manually or close the browser.")
            break
    console.print("[bold magenta]All selected jobs processed.[/bold magenta]")

async def main():
    # Phase 1
    new_jobs = await phase1_scan_and_score()
    if not new_jobs:
        console.print("[bold yellow]No new jobs found or all jobs already seen.[/bold yellow]")
        return
    # Phase 2
    selected = phase2_user_pick(new_jobs)
    if not selected:
        return
    # Phase 3
    await phase3_fill_forms(selected)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[bold red]Interrupted by user.[/bold red]")
