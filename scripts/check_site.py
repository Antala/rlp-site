"""Check a static site: well-formed HTML, a title and lang on every page, and every internal link resolving.

Usage: python3 scripts/check_site.py <site root>
"""

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
}
LINK_ATTRIBUTES = {"href", "src"}


class Page(HTMLParser):
    """One parsed page: its structural errors, ids, links and the facts every page must state.

    Every non-void element must be closed explicitly, which is stricter than HTML allows.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.errors: list[str] = []
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.has_doctype = False
        self.lang = ""
        self.title = ""
        self.title_count = 0
        self.open_elements: list[tuple[str, int]] = []

    def handle_decl(self, declaration: str) -> None:
        if declaration.lower() == "doctype html":
            self.has_doctype = True

    def handle_starttag(self, tag: str, attributes: list[tuple[str, str | None]]) -> None:
        self.record(tag, attributes)
        if tag not in VOID_ELEMENTS:
            self.open_elements.append((tag, self.getpos()[0]))

    def handle_startendtag(self, tag: str, attributes: list[tuple[str, str | None]]) -> None:
        self.record(tag, attributes)
        if tag not in VOID_ELEMENTS:
            self.errors.append(f"line {self.getpos()[0]}: <{tag}/> is not a void element")

    def handle_endtag(self, tag: str) -> None:
        line = self.getpos()[0]
        if tag in VOID_ELEMENTS:
            self.errors.append(f"line {line}: </{tag}> closes a void element")
            return
        if not self.open_elements:
            self.errors.append(f"line {line}: </{tag}> closes nothing")
            return
        open_tag, open_line = self.open_elements[-1]
        if open_tag != tag:
            self.errors.append(f"line {line}: </{tag}> closes <{open_tag}> from line {open_line}")
            return
        self.open_elements.pop()

    def handle_data(self, data: str) -> None:
        if self.open_elements and self.open_elements[-1][0] == "title":
            self.title += data

    def record(self, tag: str, attributes: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        for name, value in attributes:
            if name == "id" and value:
                if value in self.ids:
                    self.errors.append(f"line {line}: id {value!r} is used twice")
                self.ids.add(value)
            if name in LINK_ATTRIBUTES and value is not None:
                self.links.append(value)
        if tag == "html":
            self.lang = dict(attributes).get("lang") or ""
        if tag == "title":
            self.title_count += 1

    def finish(self) -> list[str]:
        self.close()
        errors = list(self.errors)
        for tag, line in self.open_elements:
            errors.append(f"line {line}: <{tag}> is never closed")
        if not self.has_doctype:
            errors.append("no <!doctype html>")
        if not self.lang.strip():
            errors.append("<html> has no lang attribute")
        if self.title_count != 1 or not self.title.strip():
            errors.append("needs exactly one non-empty <title>")
        return errors


def resolve(root: Path, page: Path, link: str) -> tuple[Path | None, str]:
    """The file an internal link names and its fragment; None for a link off the site."""
    parts = urlsplit(link)
    if parts.scheme or parts.netloc:
        return None, ""
    path = unquote(parts.path)
    if not path:
        return page, parts.fragment
    base = root if path.startswith("/") else page.parent
    target = (base / path.lstrip("/")).resolve()
    if target.is_dir():
        target = target / "index.html"
    return target, parts.fragment


def check_site(root: Path) -> list[str]:
    root = root.resolve()
    if not root.is_dir():
        return [f"{root}: no such directory"]
    paths = sorted(root.rglob("*.html"))
    if not paths:
        return [f"{root}: holds no pages"]

    pages: dict[Path, Page] = {}
    errors: list[str] = []
    for path in paths:
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        errors += [f"{path.relative_to(root)}: {error}" for error in page.finish()]
        pages[path] = page

    for path, page in pages.items():
        name = path.relative_to(root)
        for link in page.links:
            target, fragment = resolve(root, path, link)
            if target is None:
                continue
            if not target.is_relative_to(root) or not target.is_file():
                errors.append(f"{name}: {link} does not resolve")
                continue
            if fragment and (target not in pages or fragment not in pages[target].ids):
                errors.append(f"{name}: {link} names no id #{fragment}")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    root = Path(sys.argv[1])
    errors = check_site(root)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        return 1
    print(f"{len(list(root.rglob('*.html')))} pages checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
