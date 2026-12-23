from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
DOCTOR = INJECTOR.parent / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import campaign_paths as C  # noqa: E402
import mpq_listfile as LISTFILE  # noqa: E402
from doctor.mpq import mpq_rebuild  # noqa: E402


def _write_chapter(
    path: Path,
    script: bytes,
    *,
    listfile: bool,
    extra: dict[str, bytes] | None = None,
) -> None:
    files = {
        "war3map.w3i": b"map-info",
        "war3map.j": script,
        "war3map.w3t": b"items",
    }
    files.update(extra or {})
    mpq_rebuild.write_mpq(
        str(path),
        files,
        listfile=listfile,
    )


def _write_campaign(path: Path, chapter: bytes) -> None:
    mpq_rebuild.write_mpq(
        str(path),
        {
            "war3campaign.w3f": b"header\0chapter.w3x\0",
            "chapter.w3x": chapter,
        },
        listfile=False,
    )


class CampaignMetadataTests(unittest.TestCase):
    def test_title_map_is_not_an_injectable_chapter(self) -> None:
        self.assertEqual(
            C.cinematic_chapter_reason("JF00Title.w3x"),
            "chapter filename contains 'title'",
        )

    def test_order_chapter_names_uses_authored_order(self) -> None:
        names = ["c.w3m", "a.w3x", "b.w3x"]
        ordered = C.order_chapter_names(
            names,
            ["b.w3x", "c.w3m", "a.w3x"],
        )
        self.assertEqual(ordered, ["b.w3x", "c.w3m", "a.w3x"])

    def test_order_chapter_names_matches_basename(self) -> None:
        ordered = C.order_chapter_names(
            [r"z\chapter.w3x", "other.w3x"],
            ["chapter.w3x"],
        )
        self.assertEqual(ordered[0], r"z\chapter.w3x")

    def test_wts_strings_and_trigger_resolution(self) -> None:
        title = "\u5f00\u5934\u7535\u5f71"
        strings = C._campaign_wts_strings(
            ("STRING 25\r\n{\r\n%s\r\n}\r\n" % title).encode("gbk")
        )
        self.assertEqual(strings[25], title)
        self.assertEqual(
            C._resolve_campaign_text("TRIGSTR_25", strings),
            title,
        )

    def test_skipped_chapter_allows_listfile_only_change(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source_chapter = temp / "source.w3x"
            output_chapter = temp / "output.w3x"
            _write_chapter(
                source_chapter,
                b"function main takes nothing returns nothing\nendfunction\n",
                listfile=True,
            )
            _write_chapter(
                output_chapter,
                b"function main takes nothing returns nothing\nendfunction\n",
                listfile=False,
            )
            LISTFILE.preserve_or_sync_listfile(
                source_chapter,
                output_chapter,
            )
            self.assertNotEqual(
                source_chapter.read_bytes(),
                output_chapter.read_bytes(),
            )

            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_campaign(source, source_chapter.read_bytes())
            _write_campaign(output, output_chapter.read_bytes())
            C.verify_campaign_chapters(
                source,
                output,
                {"chapter.w3x"},
            )

    def test_skipped_chapter_rejects_real_content_change(self) -> None:
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source_chapter = temp / "source.w3x"
            output_chapter = temp / "output.w3x"
            _write_chapter(
                source_chapter,
                b"function main takes nothing returns nothing\nendfunction\n",
                listfile=True,
            )
            _write_chapter(
                output_chapter,
                b"function main takes nothing returns nothing\ncall BJDebugMsg(\"changed\")\nendfunction\n",
                listfile=False,
            )
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_campaign(source, source_chapter.read_bytes())
            _write_campaign(output, output_chapter.read_bytes())
            with self.assertRaisesRegex(
                ValueError,
                "skipped cinematic chapter changed",
            ):
                C.verify_campaign_chapters(
                    source,
                    output,
                    {"chapter.w3x"},
                )

    def test_model_only_skipped_chapter_allows_only_w3u_change(self) -> None:
        script = b"function main takes nothing returns nothing\nendfunction\n"
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source_chapter = temp / "source.w3x"
            output_chapter = temp / "output.w3x"
            _write_chapter(
                source_chapter,
                script,
                listfile=True,
                extra={"war3map.w3u": b"old-unit-model"},
            )
            _write_chapter(
                output_chapter,
                script,
                listfile=False,
                extra={"war3map.w3u": b"new-unit-model"},
            )
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_campaign(source, source_chapter.read_bytes())
            _write_campaign(output, output_chapter.read_bytes())

            C.verify_campaign_chapters(
                source,
                output,
                {"chapter.w3x"},
                {"chapter.w3x"},
            )

    def test_model_only_skipped_chapter_rejects_other_changes(self) -> None:
        script = b"function main takes nothing returns nothing\nendfunction\n"
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            source_chapter = temp / "source.w3x"
            output_chapter = temp / "output.w3x"
            _write_chapter(
                source_chapter,
                script,
                listfile=False,
                extra={"war3map.w3u": b"old-unit-model"},
            )
            _write_chapter(
                output_chapter,
                script + b"call BJDebugMsg(\"changed\")\n",
                listfile=False,
                extra={"war3map.w3u": b"new-unit-model"},
            )
            source = temp / "source.w3n"
            output = temp / "output.w3n"
            _write_campaign(source, source_chapter.read_bytes())
            _write_campaign(output, output_chapter.read_bytes())

            with self.assertRaisesRegex(
                ValueError,
                "model-only cinematic chapter changed unexpected content",
            ):
                C.verify_campaign_chapters(
                    source,
                    output,
                    {"chapter.w3x"},
                    {"chapter.w3x"},
                )


if __name__ == "__main__":
    unittest.main()
