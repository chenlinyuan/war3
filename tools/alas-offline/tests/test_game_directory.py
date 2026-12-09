from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1]
ROOT = APP_DIR.parents[1]
sys.path.insert(0, str(APP_DIR))

import alas_offline  # noqa: E402
import offline_core  # noqa: E402


def make_game_root(root: Path) -> Path:
    (root / "Data" / "data").mkdir(parents=True)
    (root / ".build.info").write_text(
        "Active|Build Key\n1|test\n",
        encoding="utf-8",
    )
    return root


class GameDirectoryTests(unittest.TestCase):
    def test_explicit_root_is_used(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = make_game_root(Path(temp) / "custom-game")
            builder = offline_core.OfflineBuilder(game_dir=root)

            self.assertEqual(builder.game_dir, root.resolve())
            self.assertEqual(builder._env()["WC3_GAME"], str(root.resolve()))

    def test_exe_path_resolves_to_casc_root(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = make_game_root(Path(temp) / "custom-game")
            exe = root / "_retail_" / "x86_64" / "Warcraft III.exe"
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b"MZ")

            self.assertEqual(
                offline_core.find_wc3_game_root(exe),
                root.resolve(),
            )

    def test_invalid_explicit_root_fails_without_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            invalid = Path(temp) / "not-a-game"
            invalid.mkdir()
            with self.assertRaisesRegex(
                offline_core.OfflineToolError,
                "指定的 Warcraft III 目录无效",
            ):
                offline_core.find_wc3_game_root(invalid)

    def test_gui_and_cli_expose_game_directory(self) -> None:
        source = (
            ROOT / "tools" / "alas-offline" / "alas_offline.py"
        ).read_text(encoding="utf-8")

        self.assertIn("--game-dir", source)
        self.assertIn(
            "self.game_dir_var = tk.StringVar(",
            source,
        )
        self.assertIn("选择 Warcraft III 安装目录", source)
        self.assertEqual(
            source.count(
                "game_dir=(\n"
                "                Path(self.game_dir_var.get().strip())"
            ),
            1,
        )
        self.assertEqual(
            source.count(
                "game_dir=(\n"
                "                    Path(self.game_dir_var.get().strip())"
            ),
            1,
        )


if __name__ == "__main__":
    unittest.main()
