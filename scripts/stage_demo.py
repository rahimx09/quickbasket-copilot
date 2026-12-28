"""Build a clean deployment copy beside the worktree for Vercel CLI."""

import json
from pathlib import Path
from shutil import copyfile

from copilot.demo import export_help
from copilot.knowledge import configured_search


def main() -> None:
    target = Path("../vercel-phase2")
    project = json.loads((target / ".vercel/project.json").read_text(encoding="utf8"))
    if project["projectName"] != "quickbasket-phase2":
        raise ValueError("Unexpected deployment project")
    files = [
        Path(name) for name in ("app.py", "pyproject.toml", "uv.lock", "vercel.json")
    ]
    for pattern in (
        "copilot/*.py",
        "data/*.json",
        "data/*.md",
        "data/help/*.md",
        "web/*",
    ):
        files.extend(Path(".").glob(pattern))
    for source in files:
        if not source.is_file() or source.name.startswith("."):
            continue
        destination = (
            target / "frontend" / source
            if source.parent == Path("web")
            else target / source
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, destination)
    (target / ".vercelignore").write_text(
        ".env*\n.venv/\n**/__pycache__/\nlogs/\ndb/\nqdrant_data/\n", encoding="utf8"
    )
    search = configured_search()
    try:
        export_help(search.client, search.collection, target / "data/help-index.json")
    finally:
        search.client.close()


if __name__ == "__main__":
    main()
