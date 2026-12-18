"""Local Markdown routes. Never fetch destinations or enumerate project directories."""

from dataclasses import dataclass
import html
import os
import re
from pathlib import Path, PureWindowsPath
from urllib.parse import unquote, urlsplit

from inspect_project import SKIP_DIRS, is_sensitive_name


@dataclass(frozen=True)
class Target:
    path: Path
    fragment: str = ""


def local_target(root: Path, base: Path, value: str, *, history_link: bool = False) -> Target:
    """Check each component before following it, including before resolving '..'."""
    if not value.strip():
        raise ValueError("A route needs a project-relative path or a heading.")
    name, _, fragment = value.partition("#")
    name = unquote(name.partition("?")[0])
    if name.startswith("/") or any(c in name for c in ("\\", ":", "\x00")):
        raise ValueError("Expected a local, project-relative path.")
    current = base.parent
    for part in (name or base.name).split("/"):
        if part in {"", "."}:
            continue
        if part == "..":
            if current == root:
                raise ValueError("Destination leaves the project.")
            current = current.parent
            continue
        if os.name == "nt" and (part.endswith((".", " ")) or
                                (os.path.isreserved(part) if hasattr(os.path, "isreserved")
                                 else PureWindowsPath(part).is_reserved())):
            raise ValueError("Destination has an ambiguous or reserved Windows name.")
        if part.casefold() == "_scratch":
            raise ValueError("Durable project entries cannot depend on disposable _scratch targets.")
        if not history_link and part.casefold() in {"archive", "archives"}:
            raise ValueError("Archive material cannot be an active source.")
        if part.casefold() in SKIP_DIRS | {".ssh", ".skill-build"} or is_sensitive_name(part):
            raise ValueError("Destination enters a protected location.")
        current = current / part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise ValueError("Destination traverses a link or junction.")
        if current.is_dir() and (current / ".git").exists():
            raise ValueError("Destination enters an independent repository.")
    return Target(current, unquote(fragment))


def external(value: str) -> bool:
    if value.startswith("//"):
        raise ValueError("Use an explicit URL scheme.")
    parts = urlsplit(value)
    if parts.scheme.lower() in {"http", "https"}:
        if not parts.hostname or parts.username is not None or parts.password is not None or any(c.isspace() for c in value):
            raise ValueError("Expected a web URL without embedded credentials.")
        return True
    if parts.scheme and len(parts.scheme) != 1 and parts.scheme.lower() not in {"file", "data", "javascript"}:
        return True  # App links are external references, never executable routes.
    return False


FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"(?<!\x60)(\x60+)(?!\x60).*?(?<!\x60)\1(?!\x60)")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*)$")
DEST = r'(?:<([^>\n]+)>|((?:[^\s()<>\\]|\\.|[(](?:[^()\s\\]|\\.)*[)])+))'
DEFINITION = re.compile(r"^ {0,3}\[([^\]\n]+)\]:\s*" + DEST)
LINK = re.compile(r'(?<!\\)\[([^\]\n]*)\](?:\(\s*' + DEST +
                  r'''(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*\)|\[([^\]\n]*)\])?''')
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)


def unfenced(text: str) -> str:
    result = []
    opening = ""
    in_comment = False
    for line in text.splitlines():
        marker = FENCE.match(line)
        if in_comment:
            result.append(line)  # Indentation inside a declaration is part of its content.
            in_comment = "-->" not in line
        elif opening:
            if marker and marker[1].startswith(opening) and not marker[2].strip():
                opening = ""
            result.append("")
        elif marker:
            opening = marker[1]
            result.append("")
        elif line.startswith(("    ", "\t")):
            result.append("")  # An indented code sample.
        else:
            result.append(line)
            plain = INLINE_CODE.sub(" ", line)
            in_comment = plain.rfind("<!--") > plain.rfind("-->")
    return "\n".join(result)


def ref_label(value: str) -> str:
    return " ".join(value.casefold().split())


def destination(value: str) -> str:
    return html.unescape(re.sub(r"\\([()\\])", r"\1", value))


class Markdown:
    def __init__(self, text: str):
        prose = INLINE_CODE.sub(lambda match: match[0].replace("<", "&lt;"), unfenced(text))
        visible = COMMENT.sub("", prose)
        self.lines = visible.splitlines()
        self.sections: dict[str, tuple[int, int]] = {}
        self.definitions = {}
        open_sections: list[tuple[int, str]] = []
        for i, line in enumerate(self.lines):
            definition = DEFINITION.match(line)
            if definition:
                self.definitions.setdefault(ref_label(definition[1]), destination(definition[2] or definition[3]))
                continue
            heading = HEADING.match(line)
            if not heading:
                continue
            level = len(heading[1])
            while open_sections and open_sections[-1][0] >= level:
                _, previous = open_sections.pop()
                self.sections[previous] = (self.sections[previous][0], i)
            title = re.sub(r"\s+#+\s*$", "", heading[2]).strip()
            title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
            stem = re.sub(r"[^\w -]", "", html.unescape(title).lower()).replace(" ", "-")
            anchor, suffix = stem, 0
            while anchor in self.sections:
                suffix += 1
                anchor = f"{stem}-{suffix}"
            self.sections[anchor] = (i, len(self.lines))
            open_sections.append((level, anchor))

    def links(self, fragment: str = ""):
        for value, _ in self.link_entries(fragment):
            yield value

    def link_entries(self, fragment: str = ""):
        start, end = self.sections[fragment] if fragment else (0, len(self.lines))
        for line in self.lines[start:end]:
            if DEFINITION.match(line):
                continue
            visible = INLINE_CODE.sub(" ", line)
            for match in LINK.finditer(visible):
                label, angled, plain, reference = match.groups()
                if angled or plain:
                    value = destination(angled or plain)
                elif reference is not None or ref_label(label) in self.definitions:
                    value = self.definitions.get(ref_label(reference or label))
                else:
                    continue
                # Only a marker directly after this link applies to it.
                optional = re.match(r"[ \t]*(?:（如存在）|\(如存在\)|\(optional\))",
                                    visible[match.end():], re.IGNORECASE)
                yield value, bool(optional)
