from __future__ import annotations

import os
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
ENCYCLOPEDIA_DIR = ROOT / "docs" / "百科"
sys.path.insert(0, str(APP_DIR))

import alas_offline  # noqa: E402
import generate_encyclopedia  # noqa: E402
from version import APP_VERSION, BUILD_DATE  # noqa: E402


class _ReferenceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.references: list[str] = []

    def handle_starttag(self, tag, attrs) -> None:
        values = dict(attrs)
        for name in ("href", "src"):
            value = values.get(name)
            if value:
                self.references.append(value)


class EncyclopediaSiteTests(unittest.TestCase):
    def test_generated_pages_and_assets_are_current(self) -> None:
        errors = generate_encyclopedia.check_site(
            ENCYCLOPEDIA_DIR,
            app_version=APP_VERSION,
            build_date=BUILD_DATE,
        )
        self.assertEqual(errors, [])

    def test_expected_pages_exist_and_show_current_version(self) -> None:
        expected = {
            "index.html",
            "quick-start.html",
            "modules.html",
            "talents.html",
            "equipment.html",
            "workshops.html",
            "reference.html",
        }
        self.assertEqual(
            {path.name for path in ENCYCLOPEDIA_DIR.glob("*.html")},
            expected,
        )
        index = (ENCYCLOPEDIA_DIR / "index.html").read_text(
            encoding="utf-8"
        )
        self.assertIn("ALAS 改图工具百科", index)
        self.assertIn(APP_VERSION, index)
        self.assertIn(BUILD_DATE, index)
        self.assertIn('href="assets/site.css"', index)
        self.assertIn('src="assets/site.js"', index)

    def test_local_links_and_assets_resolve_without_network(self) -> None:
        for page in ENCYCLOPEDIA_DIR.glob("*.html"):
            parser = _ReferenceParser()
            parser.feed(page.read_text(encoding="utf-8"))
            for reference in parser.references:
                with self.subTest(page=page.name, reference=reference):
                    self.assertFalse(
                        reference.startswith(("http://", "https://")),
                        "encyclopedia must stay offline",
                    )
                    if reference.startswith(("#", "mailto:")):
                        continue
                    local = reference.split("#", 1)[0]
                    self.assertTrue((page.parent / local).is_file())

    def test_atlas_interactions_are_present_without_external_data(self) -> None:
        talents = (ENCYCLOPEDIA_DIR / "talents.html").read_text(
            encoding="utf-8"
        )
        equipment = (ENCYCLOPEDIA_DIR / "equipment.html").read_text(
            encoding="utf-8"
        )
        script = (ENCYCLOPEDIA_DIR / "assets" / "site.js").read_text(
            encoding="utf-8"
        )
        self.assertIn('data-scheme-target="contract"', talents)
        self.assertIn('data-scheme-target="classic"', talents)
        self.assertIn('data-item-filter="artifacts"', equipment)
        self.assertIn('id="equipment-search"', equipment)
        self.assertIn("activateScheme", script)
        self.assertIn("applyEquipmentFilter", script)
        self.assertNotIn("fetch(", script)


class EncyclopediaEntryTests(unittest.TestCase):
    def test_source_tree_resolves_repository_index(self) -> None:
        expected = ENCYCLOPEDIA_DIR / "index.html"
        self.assertEqual(
            alas_offline.encyclopedia_index_path(frozen=False),
            expected,
        )
        self.assertEqual(
            alas_offline.expected_encyclopedia_index(frozen=False),
            expected,
        )

    def test_portable_resolution_prefers_tool_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / "docs" / "百科" / "index.html"
            target.parent.mkdir(parents=True)
            target.write_text("<!doctype html>", encoding="utf-8")

            self.assertEqual(
                alas_offline.encyclopedia_index_path(
                    executable_dir=root,
                    frozen=True,
                ),
                target.resolve(),
            )
            self.assertEqual(
                alas_offline.expected_encyclopedia_index(
                    executable_dir=root,
                    frozen=True,
                ),
                target.resolve(),
            )

    def test_portable_resolution_falls_back_to_bundled_data(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            executable_dir = root / "portable"
            bundle = root / "bundle"
            target = bundle / "docs" / "百科" / "index.html"
            target.parent.mkdir(parents=True)
            target.write_text("<!doctype html>", encoding="utf-8")

            with mock.patch.object(
                sys,
                "_MEIPASS",
                str(bundle),
                create=True,
            ):
                resolved = alas_offline.encyclopedia_index_path(
                    executable_dir=executable_dir,
                    frozen=True,
                )

            self.assertEqual(
                resolved.resolve() if resolved else None,
                target.resolve(),
            )

    def test_open_encyclopedia_uses_default_browser(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "index.html"
            target.write_text("<!doctype html>", encoding="utf-8")
            app = SimpleNamespace(messagebox=mock.Mock())
            with mock.patch.object(
                os,
                "startfile",
                create=True,
            ) as startfile:
                with mock.patch.object(
                    alas_offline,
                    "encyclopedia_index_path",
                    return_value=target,
                ):
                    alas_offline.OfflineApp.open_encyclopedia(app)

            startfile.assert_called_once_with(str(target))
            app.messagebox.showerror.assert_not_called()

    def test_missing_encyclopedia_reports_expected_path(self) -> None:
        expected = Path(r"C:\example\ALAS-Offline\docs\百科\index.html")
        app = SimpleNamespace(messagebox=mock.Mock())
        with mock.patch.object(
            alas_offline,
            "encyclopedia_index_path",
            return_value=None,
        ), mock.patch.object(
            alas_offline,
            "expected_encyclopedia_index",
            return_value=expected,
        ), mock.patch.object(
            os,
            "startfile",
            create=True,
        ) as startfile:
            alas_offline.OfflineApp.open_encyclopedia(app)

        app.messagebox.showerror.assert_called_once()
        message = app.messagebox.showerror.call_args.args[1]
        self.assertIn(str(expected), message)
        startfile.assert_not_called()

    def test_gui_declares_permanent_encyclopedia_entry(self) -> None:
        source = (APP_DIR / "alas_offline.py").read_text(encoding="utf-8")
        self.assertIn('text="百科",', source)
        self.assertIn("command=self.open_encyclopedia", source)

    def test_portable_packaging_ships_and_verifies_encyclopedia(self) -> None:
        spec = (APP_DIR / "ALAS-Offline.spec").read_text(encoding="utf-8")
        script = (APP_DIR / "build_portable.ps1").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            '(str(root / "docs" / "百科"), "docs/百科")',
            spec,
        )
        self.assertIn(
            "$EncyclopediaFolder = -join @([char]0x767E, [char]0x79D1)",
            script,
        )
        self.assertIn(
            '$EncyclopediaSource = Join-Path (Join-Path $Root "docs") '
            "$EncyclopediaFolder",
            script,
        )
        self.assertIn("Copy-Item -LiteralPath $EncyclopediaSource", script)
        self.assertIn(
            '$EncyclopediaFolder + "\\index.html"',
            script,
        )


if __name__ == "__main__":
    unittest.main()
