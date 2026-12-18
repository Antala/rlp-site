import tempfile
import unittest
from pathlib import Path

from check_site import check_site

GOOD_PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Home</title><link rel="stylesheet" href="/style.css"></head>
<body>
<p id="top"><a href="/about/">About</a> <a href="#top">Top</a> <a href="https://example.org/">Out</a><br></p>
</body>
</html>
"""

ABOUT_PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>About</title></head>
<body><h1 id="who">Who</h1><a href="/#top">Home</a> <a href="../index.html">Home</a></body>
</html>
"""


class CheckSiteTest(unittest.TestCase):
    def temporary_directory(self) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return Path(directory.name)

    def site(self, pages: dict[str, str]) -> Path:
        root = self.temporary_directory() / "site"
        root.mkdir()
        (root.parent / "outside.html").write_text(GOOD_PAGE, encoding="utf-8")
        for name, content in pages.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def good_site(self, **overrides: str) -> Path:
        pages = {"index.html": GOOD_PAGE, "about/index.html": ABOUT_PAGE, "style.css": ""}
        pages.update(overrides)
        return self.site(pages)

    def test_good_site_passes(self) -> None:
        self.assertEqual(check_site(self.good_site()), [])

    def test_missing_root_fails(self) -> None:
        root = self.temporary_directory() / "absent"
        self.assertEqual(check_site(root), [f"{root.resolve()}: no such directory"])

    def test_root_without_pages_fails(self) -> None:
        root = self.site({"style.css": ""})
        self.assertEqual(check_site(root), [f"{root.resolve()}: holds no pages"])

    def test_missing_page_fails(self) -> None:
        page = GOOD_PAGE.replace("/about/", "/missing/")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("/missing/" in error for error in errors), errors)

    def test_missing_asset_fails(self) -> None:
        page = GOOD_PAGE.replace("/style.css", "/gone.css")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("/gone.css" in error for error in errors), errors)

    def test_missing_fragment_fails(self) -> None:
        page = ABOUT_PAGE.replace("/#top", "/#nowhere")
        errors = check_site(self.good_site(**{"about/index.html": page}))
        self.assertTrue(any("#nowhere" in error for error in errors), errors)

    def test_missing_title_fails(self) -> None:
        page = GOOD_PAGE.replace("<title>Home</title>", "")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("title" in error for error in errors), errors)

    def test_empty_title_fails(self) -> None:
        page = GOOD_PAGE.replace("<title>Home</title>", "<title> </title>")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("title" in error for error in errors), errors)

    def test_missing_lang_fails(self) -> None:
        page = GOOD_PAGE.replace(' lang="en"', "")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("lang" in error for error in errors), errors)

    def test_unclosed_element_fails(self) -> None:
        page = GOOD_PAGE.replace("</p>", "")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("<p>" in error for error in errors), errors)

    def test_misnested_element_fails(self) -> None:
        page = ABOUT_PAGE.replace("<h1 id=\"who\">Who</h1>", "<h1 id=\"who\"><em>Who</h1></em>")
        errors = check_site(self.good_site(**{"about/index.html": page}))
        self.assertIn("about/index.html: line 4: </h1> closes <em> from line 4", errors)

    def test_duplicate_id_fails(self) -> None:
        page = ABOUT_PAGE.replace("<body>", '<body><p id="who"></p>')
        errors = check_site(self.good_site(**{"about/index.html": page}))
        self.assertTrue(any("who" in error for error in errors), errors)

    def test_missing_doctype_fails(self) -> None:
        page = GOOD_PAGE.replace("<!doctype html>\n", "")
        errors = check_site(self.good_site(**{"index.html": page}))
        self.assertTrue(any("doctype" in error for error in errors), errors)

    def test_link_outside_root_fails(self) -> None:
        page = ABOUT_PAGE.replace("../index.html", "../../outside.html")
        errors = check_site(self.good_site(**{"about/index.html": page}))
        self.assertIn("about/index.html: ../../outside.html does not resolve", errors)


if __name__ == "__main__":
    unittest.main()
