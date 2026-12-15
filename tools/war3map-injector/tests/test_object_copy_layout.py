from __future__ import annotations

import importlib
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
OFFLINE = ROOT / "tools" / "alas-offline"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))
sys.path.insert(0, str(OFFLINE))

import add_warglaive_lt30 as WGL  # noqa: E402
import build_engineering_terminal as ENGINEERING  # noqa: E402
import build_losttemple_talent_tree as TALENT  # noqa: E402
import gen_frostmourne_lt as FROST_OBJECT  # noqa: E402
import hand_data  # noqa: E402
import objparse  # noqa: E402
import port_item_skill_campaign as ITEM  # noqa: E402


MAX_LINE_WIDTH = 48
COLOR_OPEN = re.compile(r"\|c[0-9a-fA-F]{8}")
DESCRIPTION_FIELDS = {"aub1", "utub", "ides", "fube"}


def display_width(text: str) -> int:
    text = COLOR_OPEN.sub("", text).replace("|r", "").replace("|n", "")
    return sum(
        2 if unicodedata.east_asian_width(char) in "WF" else 1
        for char in text
    )


class ObjectCopyLayoutTests(unittest.TestCase):
    def assert_explicit_layout(self, label: str, text: str) -> None:
        self.assertNotIn("\r", text, label)
        self.assertNotIn("\n", text, label)
        self.assertNotIn("|n|n|n", text, label)
        self.assertEqual(
            len(COLOR_OPEN.findall(text)),
            text.count("|r"),
            f"{label}: unbalanced colour tags",
        )
        for line in text.split("|n"):
            if not line:
                continue
            self.assertLessEqual(
                display_width(line),
                MAX_LINE_WIDTH,
                f"{label}: line is too long for the Reforged tooltip: {line}",
            )

    def assert_entry_layouts(self, label: str, entries: list[dict]) -> None:
        for entry in entries:
            ident = str(entry.get("new", ""))
            for mod_data in entry.get("mods", []):
                field_id, value = mod_data[0], mod_data[4]
                if (
                    field_id in DESCRIPTION_FIELDS
                    and isinstance(value, str)
                ):
                    self.assert_explicit_layout(
                        f"{label}.{ident}.{field_id}",
                        value,
                    )

    def test_talent_and_contract_copy_uses_explicit_lines(self) -> None:
        for label, entries in (
            ("classic abilities", TALENT.build_entries()),
            (
                "contract abilities",
                TALENT.build_entries(artifact_contract=True),
            ),
            ("classic items", TALENT.build_item_entries()),
            (
                "contract items",
                TALENT.build_item_entries(artifact_contract=True),
            ),
        ):
            self.assert_entry_layouts(label, entries)

    def test_generated_wings_and_buffs_use_explicit_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            ability_path = work / "wing.w3a"
            item_path = work / "wing.w3t"
            buff_path = work / "wing.w3h"
            env = os.environ.copy()
            env["WINGS_CONFIG"] = "wings_config_offline_template"

            for script, output in (
                ("gen_wing.py", ability_path),
                ("gen_wing_item.py", item_path),
            ):
                subprocess.run(
                    [
                        sys.executable,
                        str(INJECTOR / script),
                        str(output),
                    ],
                    check=True,
                    capture_output=True,
                    env=env,
                )
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    (
                        "import sys; "
                        f"sys.path.insert(0, {str(INJECTOR)!r}); "
                        "import gen_w3h; "
                        "gen_w3h.build_project_buffs(sys.argv[1])"
                    ),
                    str(buff_path),
                ],
                check=True,
                capture_output=True,
                env=env,
            )

            for label, path in (
                ("wing ability", ability_path),
                ("wing item", item_path),
                ("wing buff", buff_path),
            ):
                _version, _original, entries = objparse.read_file(
                    str(path)
                )
                self.assert_entry_layouts(label, entries)

    def test_hand_copy_uses_maximum_life_and_explicit_lines(self) -> None:
        config_names = (
            "wings_config_offline_template",
            "wings_config_arthas_lich",
            "wings_config_alas_durotar_rpg",
            "wings_config_D",
            "wings_config_fate2",
            "wings_config_ortiz_old_days",
        )
        for config_name in config_names:
            config = importlib.import_module(config_name)
            with tempfile.TemporaryDirectory() as temp:
                work = Path(temp)
                item_path = work / "hand.w3t"
                ability_path = work / "hand.w3a"
                hand_data.build(
                    str(item_path),
                    str(ability_path),
                    config,
                )
                _version, _original, entries = hand_data.read_entries(
                    str(item_path)
                )

            item = next(
                entry
                for entry in entries
                if entry[1].replace("\0", "") == config.HAND["item"]
            )
            fields = {
                field_id: value
                for field_id, _kind, _level, _column, value in item[2]
            }
            for field_id in ("utub", "ides"):
                text = fields[field_id]
                self.assert_explicit_layout(
                    f"{config_name}.{field_id}",
                    text,
                )
                self.assertIn("最大生命值不低于 300", text)
                self.assertNotRegex(
                    text,
                    r"(?<!最大)生命≥",
                    f"{config_name}.{field_id}",
                )
                self.assertNotIn(
                    "击杀生命值不低于",
                    text,
                    f"{config_name}.{field_id}",
                )

    def test_artifact_and_weapon_copy_uses_explicit_lines(self) -> None:
        for label, text in (
            ("warglaive judgment", WGL.JUDGMENT_DESCRIPTION),
            ("warglaive tooltip", WGL.ITEM_TOOLTIP),
            ("warglaive description", WGL.ITEM_DESCRIPTION),
            ("warglaive charge", WGL.CHARGE_DESCRIPTION),
            ("campaign warglaive tooltip", ITEM.WARGLAIVE_ITEM_TOOLTIP),
            (
                "campaign warglaive description",
                ITEM.WARGLAIVE_ITEM_DESCRIPTION,
            ),
            (
                "campaign warglaive charge",
                ITEM.WARGLAIVE_CHARGE_DESCRIPTION,
            ),
            (
                "campaign frostmourne tooltip",
                ITEM.FROSTMOURNE_ITEM_TOOLTIP,
            ),
            (
                "campaign frostmourne description",
                ITEM.FROSTMOURNE_ITEM_DESCRIPTION,
            ),
            (
                "campaign frostmourne active",
                ITEM.FROSTMOURNE_ACTIVE_TOOLTIP,
            ),
        ):
            self.assert_explicit_layout(label, text)

        for label, entry in (
            ("lt frostmourne item", FROST_OBJECT.item_entry()),
            ("lt frostmourne spell", FROST_OBJECT.spell_entry()),
        ):
            for mod_data in entry["mods"]:
                if mod_data[0] in DESCRIPTION_FIELDS:
                    self.assert_explicit_layout(
                        f"{label}.{mod_data[0]}",
                        mod_data[4],
                    )

    def test_engineering_copy_uses_explicit_lines_and_current_terms(self) -> None:
        for label, text in (
            (
                "engineering overtime ability",
                ENGINEERING.OVERTIME_ABILITY_DESCRIPTION,
            ),
            (
                "engineering overtime buff",
                ENGINEERING.OVERTIME_BUFF_DESCRIPTION,
            ),
        ):
            self.assert_explicit_layout(label, text)

        source = (
            OFFLINE / "build_engineering_terminal.py"
        ).read_text(encoding="utf-8")
        self.assertNotIn("自动施放狂乱", source)
        self.assertNotIn("自动施放加班", source)


if __name__ == "__main__":
    unittest.main()
