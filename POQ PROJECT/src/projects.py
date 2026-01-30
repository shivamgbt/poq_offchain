import json
import os
from typing import Dict

PROJECTS_PATH = "data/projects.json"

def load_projects() -> Dict[str, dict]:
    with open(PROJECTS_PATH, "r", encoding="utf-8") as f:
        projects = json.load(f)
    return {p["project_id"]: p for p in projects}

def get_project(project_id: str) -> dict:
    projects = load_projects()
    if project_id not in projects:
        raise ValueError(f"Unknown project_id: {project_id}")
    return projects[project_id]

def project_dir(project_id: str) -> str:
    return os.path.join("data", "projects", project_id)

def project_paths(project_id: str) -> dict:
    base = project_dir(project_id)
    return {
        "items": os.path.join(base, "items.json"),
        "submissions": os.path.join(base, "submissions.json"),
        "ledger": os.path.join(base, "ledger.jsonl"),
        "results": os.path.join(base, "results.json"),
        "needs_more_signal": os.path.join(base, "needs_more_signal.json"),
    }
