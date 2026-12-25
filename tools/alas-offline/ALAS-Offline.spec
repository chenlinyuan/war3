# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path


app_dir = Path(SPECPATH)
root = app_dir.parents[1]
wing_source = root / "maps" / "_wing_src"

datas = [
    (
        str(root / "tools" / "recover" / "patch_forsaken_301_wct.py"),
        "tools/recover",
    ),
    (
        str(
            root / "tools" / "recover"
            / "patch_forsaken_301_source_fixes.py"
        ),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "compact_campaign.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "compact_map.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "offline_save_repair.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "compute_map_checksum.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "research_map_checksum.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "w3z_probe.js"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "patch_w3z_map_identity.js"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "w3z_map_checksum_repair" / "w3z.py"),
        "tools/recover/w3z_map_checksum_repair",
    ),
    (
        str(
            root / "tools" / "recover"
            / "w3z_map_checksum_repair" / "statstring.py"
        ),
        "tools/recover/w3z_map_checksum_repair",
    ),
    (
        str(
            root / "tools" / "recover"
            / "w3z_map_checksum_repair" / "README.txt"
        ),
        "tools/recover/w3z_map_checksum_repair",
    ),
    (
        str(
            root / "tools" / "recover"
            / "w3z_map_checksum_repair" / "LICENSE"
        ),
        "tools/recover/w3z_map_checksum_repair",
    ),
    (
        str(root / "tools" / "recover" / "patch_forsaken_pest_bug.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "patch_forsaken_sapper_tunnel.py"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "forsaken_pest_nest_death.lua"),
        "tools/recover",
    ),
    (
        str(root / "tools" / "recover" / "forsaken_sapper_tunnel_fix.lua"),
        "tools/recover",
    ),
    (str(root / "scripts"), "scripts"),
    (str(root / "synthesis"), "synthesis"),
    (str(root / "heroes"), "heroes"),
    (str(root / "docs" / "百科"), "docs/百科"),
    (
        str(
            root / "maps" / "port" / "lost_temple_30"
            / "LostTempleLV_BladeMaster30.w3x"
        ),
        "maps/port/lost_temple_30",
    ),
]

for source in app_dir.rglob("*"):
    if not source.is_file():
        continue
    relative = source.relative_to(app_dir)
    if (
        any(part in {"__pycache__", ".pytest_cache"} for part in relative.parts)
        or source.suffix.lower() in {".pyc", ".pyo"}
        or relative.as_posix() == "ALAS-Offline.spec"
    ):
        continue
    datas.append(
        (
            str(source),
            str(Path("tools/alas-offline") / Path(relative).parent),
        )
    )

injector_root = root / "tools" / "war3map-injector"
for source in injector_root.glob("*.py"):
    if source.name.startswith("_"):
        continue
    if (
        source.name.startswith("wings_config_offline_")
        and source.name != "wings_config_offline_template.py"
    ):
        continue
    datas.append(
        (str(source), "tools/war3map-injector")
    )
for name in (
    "_wing.w3a",
    "_wing_nohand.w3a",
    "_wing_item.w3t",
    "_wing_item_nohand.w3t",
    "_wing_unit.w3u",
    "_wing_buff.w3h",
    "_b30b_item.w3t",
    "_hand.w3t",
    "_lt_hand.w3a",
    "_itemabil.txt",
    "paged_item_search.j",
    "classic_item_chat.j",
    "reforged_compat.j",
    "_patch_hm3w_name.py",
    "_patch_backpack_switch.py",
    "_campaign_patch_registry.py",
    "_unitids.txt",
    "sfmpq_add_file.ps1",
):
    datas.append(
        (str(injector_root / name), "tools/war3map-injector")
    )
for source in (injector_root / "campaign_plugins").rglob("*"):
    if not source.is_file():
        continue
    relative = source.relative_to(injector_root)
    if (
        any(part == "__pycache__" for part in relative.parts)
        or "tests" in relative.parts
        or source.suffix.lower() in {".pyc", ".pyo"}
    ):
        continue
    datas.append(
        (
            str(source),
            str(
                Path("tools/war3map-injector")
                / Path("campaign_plugins")
                / Path(relative).parent.relative_to("campaign_plugins")
            ),
        )
    )
classic_shop_payload = (
    root / "tools" / "alas-classic" / "payload" / "shops"
)
for source in classic_shop_payload.rglob("*"):
    if not source.is_file():
        continue
    relative = source.relative_to(classic_shop_payload)
    datas.append(
        (
            str(source),
            str(
                Path("tools")
                / "alas-classic"
                / "payload"
                / "shops"
                / Path(relative).parent
            ),
        )
    )
datas.append(
    (
        str(injector_root / "_sfmpq" / "SFmpq.dll"),
        "tools/war3map-injector/_sfmpq",
    )
)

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
    if not source.is_file():
        raise FileNotFoundError(
            "Required portable-build asset is missing: " + str(source)
        )
    datas.append((str(source), "maps/_wing_src"))

doctor_root = root / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
doctor_destination = "tools/_devos-map-doctor/devos-map-doctor-main"
for source in doctor_root.rglob("*"):
    if not source.is_file():
        continue
    relative = source.relative_to(doctor_root)
    if (
        any(part.startswith(".") or part == "__pycache__" for part in relative.parts)
        or relative.parts[0] not in {"assets", "doctor", "native"}
        and relative.as_posix() != "DevosMapDoctor.py"
    ):
        continue
    datas.append(
        (
            str(source),
            str(Path(doctor_destination) / Path(relative).parent),
        )
    )

hiddenimports = [
    "tkinter",
    "tkinter.ttk",
    "tkinter.scrolledtext",
    "tkinter.filedialog",
    "tkinter.messagebox",
    "PIL",
    "PIL.Image",
    "PIL.ImageEnhance",
    "PIL.ImageFilter",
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
        str(root / "tools" / "war3map-injector"),
        str(doctor_root),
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
    name="ALAS-Offline",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

exe_worker = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ALAS-Offline-Worker",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe_gui,
    exe_worker,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ALAS-Offline",
)
