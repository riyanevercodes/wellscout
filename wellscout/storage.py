import json
import os
from pathlib import Path
from typing import Any

# Project root directory (assumes this file is in wellscout/ directory)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Common file paths
RESUME_PATH = PROJECT_ROOT / 'resume.txt'
APPLICANT_INFO_PATH = PROJECT_ROOT / 'applicant_info.json'
SEEN_JOBS_PATH = PROJECT_ROOT / 'seen_jobs.json'
RESULTS_PATH = PROJECT_ROOT / 'results.json'

def load_json(file_path: Path) -> Any:
    """Load JSON from a file. Returns None if the file does not exist."""
    if not file_path.is_file():
        return None
    with file_path.open('r', encoding='utf-8') as f:
        return json.load(f)

def save_json(data: Any, file_path: Path) -> None:
    """Write JSON data to a file, creating parent directories if necessary."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open('w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def read_resume() -> str:
    """Read the resume text. Raises a clear error if missing."""
    if not RESUME_PATH.is_file():
        raise FileNotFoundError("Resume file not found. Please create 'resume.txt' in the project root.")
    return RESUME_PATH.read_text(encoding='utf-8')

def load_applicant_info() -> dict:
    """Load applicant info JSON. Returns an empty dict if missing (will be caught later)."""
    data = load_json(APPLICANT_INFO_PATH)
    return data if isinstance(data, dict) else {}

def load_seen_jobs() -> list:
    data = load_json(SEEN_JOBS_PATH)
    return data if isinstance(data, list) else []

def save_seen_jobs(jobs: list) -> None:
    save_json(jobs, SEEN_JOBS_PATH)

def load_results() -> list:
    data = load_json(RESULTS_PATH)
    return data if isinstance(data, list) else []

def save_results(jobs: list) -> None:
    save_json(jobs, RESULTS_PATH)

__all__ = [
    'PROJECT_ROOT', 'RESUME_PATH', 'APPLICANT_INFO_PATH', 'SEEN_JOBS_PATH', 'RESULTS_PATH',
    'load_json', 'save_json', 'read_resume', 'load_applicant_info',
    'load_seen_jobs', 'save_seen_jobs', 'load_results', 'save_results'
]
