"""Initialize a standalone project with local Git and optional collaboration guidance."""
from __future__ import annotations

import argparse
import sys
import os
from pathlib import Path
import subprocess


RULES = (
    "_scratch/", ".env*", "*.pem", "*.key", "*.p12", "*.pfx", "*.keystore",
    "credentials.json", "secrets.json", "__pycache__/", ".DS_Store", "Thumbs.db",
)


def git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def worktree(root: Path) -> Path | None:
    if any(os.environ.get(name) for name in (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    )):
        raise ValueError("Git environment overrides active. Check the intended checkout.")
    result = git(root, "rev-parse", "--show-toplevel")
    if result.returncode == 0:
        return Path(result.stdout.strip()).resolve()
    for folder in (root, *root.parents):
        marker = folder / ".git"
        if marker.exists() or marker.is_symlink() or marker.is_junction():
            raise ValueError("Cannot verify existing Git metadata. Check repository access first.")
    if git(root, "rev-parse", "--is-bare-repository").stdout.strip() == "true":
        raise ValueError("A bare Git repository cannot be bootstrapped as a working tree.")
    return None


def verify(root: Path) -> None:
    if worktree(root) != root.resolve():
        raise ValueError("Expected a standalone Git working tree at the project root.")
    ignore = root / ".gitignore"
    if ignore.is_symlink() or not ignore.is_file():
        raise ValueError("Missing regular project .gitignore.")
    for sample in ("_scratch/probe.tmp", ".env.local"):
        # These are hypothetical paths. Do not open or create any sensitive files.
        if git(root, "check-ignore", "--no-index", "-q", "--", sample).returncode != 0:
            raise ValueError(f"Check ignore rules for {sample}.")


def new_guide(root: Path) -> str | None:
    """Prepare a standalone guide. Preserve any existing instructions verbatim."""
    entry = root / "AGENTS.md"
    if entry.is_symlink() or entry.is_junction() or (entry.exists() and not entry.is_file()):
        raise ValueError("Inspect the existing AGENTS.md path before initializing.")
    if entry.exists():
        return None
    template = Path(__file__).resolve().parents[1] / "assets/templates/AGENTS.md.template"
    return template.read_text(encoding="utf-8").replace("{{PROJECT_NAME}}", root.name)


def initialize(root: Path, *, seed_agents: bool = False) -> str:
    root = root.absolute()
    if any(p.is_symlink() or p.is_junction() for p in (root, *root.parents)):
        raise ValueError("Select the actual project path outside links and junctions.")
    root = root.resolve()
    if not root.is_dir() or root == Path(root.anchor) or root == Path.home().resolve():
        raise ValueError("Choose an existing project directory, not a drive or home root.")
    existing = worktree(root)
    if existing is not None:
        return f"Reusing existing checkout at {existing}. No changes made."
    guide = new_guide(root) if seed_agents else None
    ignore = root / ".gitignore"
    if ignore.is_symlink() or ignore.is_junction() or (
        ignore.exists() and (not ignore.is_file() or ignore.stat().st_nlink != 1)
    ):
        raise ValueError("Inspect the existing .gitignore path before initializing.")
    rules = ignore.read_text(encoding="utf-8-sig") if ignore.exists() else ""
    present = set(rules.splitlines())
    missing = [rule for rule in RULES if rule not in present]
    result = git(root, "init", "-b", "main")
    if result.returncode:
        raise ValueError("Git initialization failed. Check the project path and permissions.")
    if missing:
        with ignore.open("a", encoding="utf-8", newline="\n") as stream:
            if rules and not rules.endswith("\n"):
                stream.write("\n")
            stream.write("\n".join(missing) + "\n")
    verify(root)
    status = f"Initialized local Git at {root} on main. Nothing staged or committed."
    if guide is not None:
        with (root / "AGENTS.md").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(guide)
        status += " Created AGENTS.md. Add the actual project scope and sources."
    elif seed_agents:
        status += " Preserved existing AGENTS.md. Review its collaboration rules."
    return status


if __name__ == "__main__":
    # Preserve project names and findings even when Windows pipes default to a legacy code page.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--init-project", action="store_true",
                      help="Set up local Git, ignore rules and a missing AGENTS.md in a new project.")
    mode.add_argument("--init", action="store_true", help="Set up only local Git and ignore rules.")
    args = parser.parse_args()
    try:
        if args.init or args.init_project:
            print(initialize(args.root, seed_agents=args.init_project))
        else:
            verify(args.root)
            print("Git root and ignore checks passed.")
    except (ValueError, OSError) as error:
        parser.error(str(error))
