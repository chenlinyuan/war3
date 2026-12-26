# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path


app_dir = Path(SPECPATH)
root = app_dir.parents[1]
install_name = os.environ.get("ALAS_CLASSIC_INSTALL_NAME", "ALAS-Classic")
injector = root / "tools" / "war3map-injector"
doctor = root / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
offline = root / "tools" / "alas-offline"

datas = []

for source in app_dir.rglob("*"):
    if not source.is_file() or source.suffix in {".pyc", ".pyo"}:
        continue
    if "__pycache__" in source.parts or source.name.endswith(".spec"):
        continue
    relative = source.relative_to(app_dir)
    if relative.parts[0] == "tests":
        continue
    datas.append(
        (
            str(source),
            str(Path("tools/alas-classic") / Path(relative).parent),
        )
    )

for source in injector.glob("*.py"):
    if source.name.startswith("_"):
        continue
    datas.append((str(source), "tools/war3map-injector"))

for name in (
    "_hand.w3t",
    "_lt_hand.w3a",
    "_wing.w3a",
    "_wing_item.w3t",
    "_wing_unit.w3u",
    "_wing_buff.w3h",
    "wing_copy_contract.py",
    "wings_config_forsaken_301.py",
    "wings_config_forsaken_undead.py",
    "wings_config_forsaken_human.py",
    "wings_config_forsaken_curse4.py",
    "gen_wing.py",
    "gen_wing_item.py",
    "gen_w3u.py",
    "gen_w3h.py",
    "hand_data.py",
    "paged_item_search.j",
    "classic_item_chat.j",
    "reforged_compat.j",
):
    datas.append((str(injector / name), "tools/war3map-injector"))

for source in (root / "scripts" / "item-browser").rglob("*"):
    if source.is_file() and "__pycache__" not in source.parts:
        relative = source.relative_to(root / "scripts")
        datas.append(
            (
                str(source),
                str(Path("scripts") / Path(relative).parent),
            )
        )

for source in (root / "heroes" / "frostmourne").rglob("*"):
    if source.is_file() and "__pycache__" not in source.parts:
        relative = source.relative_to(root / "heroes")
        datas.append(
            (
                str(source),
                str(Path("heroes") / Path(relative).parent),
            )
        )
for source in (root / "heroes" / "item_icons").glob("*"):
    if source.is_file():
        datas.append((str(source), "heroes/item_icons"))

wing_source = root / "maps" / "伏魔战记.w3x.orig"
wing_fallback = root / "maps" / "_wing_src"
wing_names = (
    "wingofthelucifer.mdx",
    "wingblack4.blp",
    "fwind.mdx",
    "fwing.blp",
    "doomgguardwings.mdx",
    "Wings (6).mdx",
    "Wings (6)_1.blp",
    "Wings (6)_2.blp",
    "Wings (6)_3.blp",
    "Wings (6)_4.blp",
    "Wings (6)_5.blp",
    "Wings (6)_6.blp",
    "Wings (6)_7.blp",
    "Wings (12).mdx",
    "Wings (12).blp",
    "anchibang0100.mdx",
    "anchibang01.blp",
    "anchibang02.blp",
    "anchibang03.blp",
    "anchibang04.blp",
    "Chest_Purple.mdx",
    "Chest_Yellow.mdx",
    "Chest_Black.mdx",
    "Chest_LightBlue.mdx",
    "Chest_Legendary.mdx",
    "ChestOrangeRunes1.blp",
    "ChestOrangeRunes2.blp",
    "StormfallRed.mdx",
    "ssw1.mdx",
)
for name in wing_names:
    source = wing_source / name
    destination = "maps/" + wing_source.name
    if not source.is_file():
        source = wing_fallback / name
        destination = "maps/_wing_src"
    datas.append((str(source), destination))

for source in offline.glob("*.py"):
    datas.append((str(source), "tools/alas-offline"))
for name in (
    "BTNDemonicWarglaives.blp",
    "BTNGarrekCharge.blp",
    "DemonAvatarCasterSilent.mdx",
    "DISBTNDemonicWarglaives.blp",
    "DISBTNGarrekCharge.blp",
):
    datas.append((
        str(offline / "assets" / "generated" / name),
        "tools/alas-offline/assets/generated",
    ))
for name in ("pjass.exe", "game_item_catalog_classic.tsv"):
    datas.append((str(offline / "assets" / name), "tools/alas-offline/assets"))

datas.append((
    str(root / "synthesis" / "lost_temple_recipes.json"),
    "synthesis",
))

for source in doctor.rglob("*"):
    if not source.is_file():
        continue
    relative = source.relative_to(doctor)
    if any(part.startswith(".") or part == "__pycache__" for part in relative.parts):
        continue
    if relative.parts[0] not in {"assets", "doctor", "native"} and relative.as_posix() != "DevosMapDoctor.py":
        continue
    datas.append(
        (
            str(source),
            str(Path("tools/_devos-map-doctor/devos-map-doctor-main") / Path(relative).parent),
        )
    )

hiddenimports = [
    "tkinter",
    "tkinter.ttk",
    "tkinter.filedialog",
    "tkinter.messagebox",
    "tkinter.scrolledtext",
    "PIL",
    "PIL.Image",
    "PIL.ImageOps",
    "doctor.fix.shrink",
    "doctor.triggers.wtg",
    "numpy",
    "ctypes.wintypes",
    "msvcrt",
    "winreg",
]

a = Analysis(
    [str(app_dir / "launcher.py")],
    pathex=[
        str(app_dir),
        str(injector),
        str(doctor),
        str(offline),
    ],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe_gui = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ALAS-Classic",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
exe_cli = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ALAS-Classic-CLI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
)

coll = COLLECT(
    exe_gui,
    exe_cli,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=install_name,
)
