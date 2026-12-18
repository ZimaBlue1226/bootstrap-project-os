#!/usr/bin/env python3
"""Read-only validation of the project routes selected for a task."""

from __future__ import annotations

import argparse
import sys
import json
import re
from pathlib import Path
from typing import Any

from project_routes import COMMENT, INLINE_CODE, Markdown, Target, external, local_target, unfenced


CORE_FILES = {  # Historical names, not required files.
    "collaboration_rules": "AGENTS.md",
    "stable_context": "project_context.md",
    "artifact_navigation": "artifact_index.md",
}
OPTIONAL_ROLES = {"current_work", "durable_decisions", "effective_history"}
MARKDOWN = {".md", ".markdown", ".mdown"}
ENTRY_CANDIDATES = ("AGENTS.md", "README.md", "CLAUDE.md")
LEGACY_GUIDE_TOKENS = {
    "{{PROJECT_SPECIFIC_PURPOSE_OR_SCOPE}}", "{{WHEN_TO_USE_WHICH_EXISTING_SOURCE}}",
    "{{WORKING_AGREEMENTS_THAT_AFFECT_ACTION}}",
}


class EmptyDocument(ValueError):
    """An existing textual source has no content."""


def declaration(text: str, key: str) -> str | None:
    visible = INLINE_CODE.sub(" ", unfenced(text))
    prefix = r"<!--\s*project-os:" + re.escape(key) + "="
    starts = re.findall(prefix, visible)
    if not starts:
        return None
    match = re.search(prefix + r"(.*?)-->", visible, re.DOTALL)
    if len(starts) != 1 or match is None:
        raise ValueError(f"Expected one complete project-os:{key} comment.")
    return match[1].strip()


def resolve_roles(agents: str) -> dict[str, str]:
    """Read explicit legacy declarations. An ordinary Markdown entry needs none."""
    value = declaration(agents, "role-map")
    if value is None:
        return {"collaboration_rules": "AGENTS.md"}

    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate role key: {key}")
            result[key] = value
        return result

    mapping = json.loads(value, object_pairs_hook=unique_keys)
    if not isinstance(mapping, dict):
        raise ValueError("Role map must be a JSON object.")
    for role, source in mapping.items():
        if role not in CORE_FILES and role not in OPTIONAL_ROLES:
            raise ValueError(f"Unknown role: {role}")
        if not isinstance(source, str) or not source.strip() or source != source.strip():
            raise ValueError(f"Invalid source for {role}.")
        if role == "collaboration_rules" and source != "AGENTS.md":
            raise ValueError("The legacy collaboration_rules mapping identifies AGENTS.md.")
    return {"collaboration_rules": "AGENTS.md", **mapping}


class RouteCheck:
    def __init__(self, root: Path):
        self.root = root
        self.base = root / "AGENTS.md"
        self.issues: list[dict[str, str]] = []
        self.documents: dict[Path, Markdown] = {}
        self.texts: dict[Path, str] = {}
        self.role_sources: dict[str, str] = {}
        self.external_roles: list[str] = []
        self.grounding_status = "undeclared"
        self.checked_links = 0

    def report(self, code, message, path, severity="error"):
        item = {"severity": severity, "code": code, "message": message, "path": path}
        if item not in self.issues:
            self.issues.append(item)

    def name(self, target):
        path = target.path.relative_to(self.root).as_posix()
        return f"{path}#{target.fragment}" if target.fragment else path

    def read_text(self, path):
        if path not in self.texts:
            content = path.read_text(encoding="utf-8-sig")
            if not content.strip():
                raise EmptyDocument("Source document is empty.")
            self.texts[path] = content
        return self.texts[path]

    def document(self, target):
        path = target.path
        if path not in self.documents:
            self.documents[path] = Markdown(self.read_text(path))
        doc = self.documents[path]
        if target.fragment and target.fragment not in doc.sections:
            raise ValueError(f"Missing Markdown heading: {target.fragment}")
        return doc

    def verify(self, target, *, owner=False):
        path = target.path
        markdown = path.suffix.lower() in MARKDOWN
        if not path.exists() or ((owner or markdown) and not path.is_file()):
            self.report("missing-core-role" if owner else "missing-target",
                        "Declared destination is missing or has the wrong type.", self.name(target))
            return False
        try:
            if markdown:
                self.document(target)
            elif owner and path.suffix.lower() in {".txt", ".rst"}:
                self.read_text(path)
        except EmptyDocument as exc:
            self.report("empty-core-file" if owner or path == self.base else "invalid-document",
                        str(exc), self.name(target))
            return False
        except (OSError, ValueError) as exc:
            self.report("unreadable-role-source" if owner else "invalid-document", str(exc), self.name(target))
            return False
        if target.fragment and not markdown:
            self.report("fragment-not-checked", "Check the fragment in the asset's renderer.", self.name(target), "review")
        return True

    def legacy_sources(self):
        text = self.texts[self.base]
        sources = resolve_roles(text)
        links = set(self.documents[self.base].links())
        prose = COMMENT.sub("", unfenced(text))
        for role, name in CORE_FILES.items():
            if role in sources:
                continue
            token = re.escape(name)
            old_reference = not links and re.search(rf"(?m)^\s*{token}\s*$|\x60{token}\x60", prose)
            if name in links or old_reference:
                if local_target(self.root, self.base, name).path.is_file():
                    sources[role] = name
        return sources

    def register_legacy(self):
        self.role_sources = self.legacy_sources()
        for role, source in self.role_sources.items():
            if role == "collaboration_rules":
                continue
            try:
                if external(source):
                    if not source.startswith(("http://", "https://")):
                        raise ValueError("External role owners must be HTTP(S) URLs.")
                    if role not in self.external_roles:
                        self.external_roles.append(role)
                    self.report("external-role-unverified", f"External owner for {role}.", "AGENTS.md", "review")
                    continue
                target = local_target(self.root, self.base, source)
                if self.verify(target, owner=True) and role == "stable_context" and target.path in self.texts:
                    try:
                        marker = declaration(self.texts[target.path], "grounding-status")
                        if marker is not None:
                            if marker not in {"ready", "needs-input"}:
                                raise ValueError("Unknown grounding status.")
                            self.grounding_status = marker
                        if marker == "needs-input":
                            self.report("declared-context-gap", "Check the declared context gap.", source, "review")
                    except ValueError as exc:
                        self.report("invalid-grounding-marker", str(exc), source)
            except (ValueError, OSError) as exc:
                self.report("unsafe-role-source", str(exc), "AGENTS.md")

    def check_outgoing(self, target):
        doc = self.documents.get(target.path)
        if doc is None:
            return
        for value, optional in doc.link_entries(target.fragment):
            if value is None:
                self.report("missing-reference", "Missing Markdown reference definition.", self.name(target))
                continue
            try:
                if not external(value):
                    linked = local_target(self.root, target.path, value, history_link=True)
                    self.checked_links += 1
                    if optional and not linked.path.exists():
                        self.report("missing-optional", "Optional local destination is absent.",
                                    self.name(linked), "review")
                    elif any(p.casefold() in {"archive", "archives"}
                             for p in linked.path.relative_to(self.root).parts):
                        if not linked.path.exists() or (linked.path.suffix.lower() in MARKDOWN
                                                        and not linked.path.is_file()):
                            self.report("missing-target", "Historical destination missing.", self.name(linked))
                        elif linked.fragment:
                            self.report("fragment-not-checked", "Archive headings not inspected.",
                                        self.name(linked), "review")
                    else:
                        self.verify(linked)
            except (OSError, ValueError) as exc:
                self.report("unsafe-route", str(exc), self.name(target))

    def matching_links(self, start, goal):
        doc = self.documents.get(start.path)
        if doc is None:
            return
        for value in doc.links(start.fragment):
            if value is None:
                continue
            try:
                if external(value):
                    continue
                linked = local_target(self.root, start.path, value)
            except (OSError, ValueError):
                continue  # Unrelated links are outside a selected chain.
            if linked.path != goal.path or (goal.fragment and linked.fragment and linked.fragment != goal.fragment):
                continue
            yield goal if goal.fragment else linked

    def route(self, names):
        first = local_target(self.root, self.base, names[0])
        if not self.verify(first):
            return
        if first.path == self.base and not first.fragment and len(names) == 1:
            try:
                self.register_legacy()
            except (ValueError, OSError) as exc:
                self.report("invalid-role-map", str(exc), "AGENTS.md")
        if len(names) == 1:
            self.check_outgoing(first)
            return
        current = [first]
        for name in names[1:]:
            goal = local_target(self.root, self.base, name)
            found = list(dict.fromkeys(link for start in current for link in self.matching_links(start, goal)))
            if not found:
                self.report("unreachable-hop", f"No link to {self.name(goal)} in the reachable source or sections.",
                            ", ".join(self.name(target) for target in current))
                return
            self.checked_links += 1
            if not self.verify(goal):
                return
            doc = self.documents.get(goal.path)
            if doc is None:
                if not goal.fragment and found[0].fragment:
                    self.verify(found[0])
                current = found
            else:
                current = [target for target in found if not target.fragment or target.fragment in doc.sections]
                if not current:
                    self.verify(found[0])  # Report the broken incoming fragment.
                    return

    def rendered(self, source, tokens):
        target = local_target(self.root, self.base, source)
        if target.fragment or target.path.suffix.lower() not in MARKDOWN:
            raise ValueError("--rendered expects a project-relative Markdown output file.")
        if self.verify(target):
            remaining = sorted(token for token in tokens if token in self.texts[target.path])
            if remaining:
                self.report("unresolved-placeholder", "Unfilled package tokens: " + ", ".join(remaining), source)

    def review_agreements(self, template: Path):
        """Prompt for the local context only if a seed has not yet been adapted."""
        if self.base not in self.documents:
            return
        seed = template.read_text(encoding="utf-8").replace("{{PROJECT_NAME}}", self.root.name)
        if self.texts[self.base].strip() == seed.strip():
            self.report("scope-review",
                        "Guide is still the generated seed. Add known project scope and real sources.",
                        "AGENTS.md", "review")


def validate(root: Path, routes=None, rendered=(), *, new_project=False) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"Project root is not a directory: {root}")
    check = RouteCheck(root)
    if new_project:
        from bootstrap_git import verify
        try:
            verify(root)
        except (ValueError, OSError) as exc:
            check.report("git-bootstrap", str(exc), ".")
        for file in root.iterdir():
            if file.name.casefold() in {"current_work.md", "current-work.md", "current work.md"}:
                check.report("retired-handoff", "Keep next steps with the relevant task or draft.", file.name)
    selection = list(routes or [])
    if new_project:
        if ["AGENTS.md"] not in selection:
            selection.insert(0, ["AGENTS.md"])
        rendered = list(dict.fromkeys(["AGENTS.md", *rendered]))
    if not selection and not rendered:
        for name in ENTRY_CANDIDATES:
            candidate = root / name
            if candidate.is_symlink() or candidate.exists():
                selection = [[name]]
                break
        else:
            check.report("entry-not-selected", "Select the project's existing entry with --route PATH.", ".")
    for route in selection:
        if not route:
            raise ValueError("An empty route has no starting point.")
        try:
            check.route(route)
        except (OSError, ValueError) as exc:
            check.report("unsafe-role-source", str(exc), "(selected route)")
    if rendered:
        templates = Path(__file__).resolve().parents[1] / "assets/templates"
        tokens = {token for file in templates.glob("*.template")
                  for token in re.findall(r"\{\{\w+\}\}", file.read_text(encoding="utf-8"))}
        tokens.update(LEGACY_GUIDE_TOKENS)
        for source in rendered:
            try:
                check.rendered(source, tokens)
            except (OSError, ValueError) as exc:
                check.report("invalid-rendered-source", str(exc), "(selected template output)")
        if new_project:
            check.review_agreements(templates / "AGENTS.md.template")
    errors = sum(item["severity"] == "error" for item in check.issues)
    return {
        "project_root": str(root),
        "status": "invalid" if errors else "valid",
        "structure_status": "fail" if errors else "pass",
        "semantic_status": "not_checked",
        "routes": selection,
        "rendered": list(rendered),
        "checked_local_links": check.checked_links,
        "role_sources": check.role_sources,
        "external_roles": check.external_roles,
        "grounding_status": check.grounding_status,
        "errors": errors,
        "review_items": len(check.issues) - errors,
        "issues": check.issues,
        "note": "Only the selected routes and declarations were checked. External access and task behavior were not tested.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Project root directory.")
    parser.add_argument("--route", nargs="+", action="append", metavar="PATH[#HEADING]",
                        help="Check one source's links, or an ordered chain of project-relative destinations. Repeatable.")
    parser.add_argument("--rendered", action="append", default=[], metavar="FILE",
                        help="Check a newly rendered package template for its unfilled tokens.")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    parser.add_argument("--new-project", action="store_true",
                        help="Also check AGENTS.md, local Git, ignore rules and retired handoffs in a fresh project.")
    args = parser.parse_args()
    try:
        report = validate(args.root, args.route, args.rendered, new_project=args.new_project)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Project OS structure: {report['status'].upper()}; semantic review: NOT CHECKED")
        for route in report["routes"]:
            print("Route: " + " -> ".join(route))
        print(f"Errors: {report['errors']}; review items: {report['review_items']}; local links: {report['checked_local_links']}")
        for item in report["issues"]:
            print(f"- {item['severity'].upper()} {item['code']} [{item['path']}]: {item['message']}")
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    # Preserve project names and findings even when Windows pipes default to a legacy code page.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
