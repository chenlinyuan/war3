"""收集游戏标准单位 ID + 名称 + 护甲类型（用于官方地图如 Lost Temple）。

来源:
  1. 游戏 unitdata.slk (X1 = 单位 ID)
  2. 游戏 unitbalance.slk (X34 = 护甲类型 defType)
  3. 游戏各 races unitstrings.txt (单位名)

输出 _unitids.txt: id<TAB>name<TAB>armor
"""
import re, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.environ.get("ALAS_UNITIDS_DIR") or HERE
LEGACY_GAME_UNITS = r"H:\Games\War3\ojzrqpjb\share\mpq\units\units"
ROOT = os.path.dirname(os.path.dirname(HERE))
DOCTOR = os.path.join(ROOT, "tools", "_devos-map-doctor", "devos-map-doctor-main")

UNIT_STRINGS = [
    "humanunitstrings.txt",
    "orcunitstrings.txt",
    "undeadunitstrings.txt",
    "nightelfunitstrings.txt",
    "neutralunitstrings.txt",
    "campaignunitstrings.txt",
]


def parse_slk_col(source, col):
    """返回 {unitId: value}，col 为列号。"""
    raw = source if isinstance(source, bytes) else open(source, "rb").read()
    t = raw.decode("utf-8", "replace")
    cur_x = 1
    cur_y = 1
    rows = {}
    for m in re.finditer(r'C;([^K]*);K"((?:[^"]|"")*)"', t):
        coords = m.group(1)
        val = m.group(2).replace('""', '"')
        xm = re.search(r"X(\d+)", coords)
        ym = re.search(r"Y(\d+)", coords)
        if xm:
            cur_x = int(xm.group(1))
        if ym:
            cur_y = int(ym.group(1))
        rows.setdefault(cur_y, {})[cur_x] = val
    out = {}
    for y in sorted(rows):
        r = rows[y]
        if 1 in r and col in r and len(r[1]) == 4:
            out[r[1]] = r[col]
    return out


def parse_strings(source):
    """从 unitstrings.txt 提取 {id: name}。"""
    t = source if isinstance(source, bytes) else open(source, "rb").read()
    for enc in ("utf-8", "gbk"):
        try:
            t = t.decode(enc)
            break
        except Exception:
            continue
    else:
        t = t.decode("latin-1")
    names = {}
    cur = None
    for line in t.splitlines():
        s = line.strip()
        m = re.match(r"^\[([0-9A-Za-z]{4})\]$", s)
        if m:
            cur = m.group(1)
            continue
        if cur and s.lower().startswith("name="):
            names[cur] = s.split("=", 1)[1]
            cur = None
    return names


def find_game_root():
    candidates = []
    for variable in ("WC3_GAME", "WC3_GAME_ROOT"):
        value = os.environ.get(variable)
        if value:
            candidates.append(value)
    candidates.extend(
        (
            r"H:\Games\Warcraft III",
            r"H:\Games\Warcraft III Reforged",
            r"C:\Program Files (x86)\Warcraft III",
            r"C:\Program Files\Warcraft III",
            r"C:\Warcraft III",
        )
    )
    for candidate in candidates:
        for root in (candidate, os.path.dirname(candidate)):
            if (
                os.path.isfile(os.path.join(root, ".build.info"))
                and os.path.isdir(os.path.join(root, "Data", "data"))
            ):
                return root
    return None


def read_casc_inputs():
    root = find_game_root()
    if root is None:
        return None
    sys.path.insert(0, DOCTOR)
    from doctor.data.casc_wc3 import CascWC3

    casc = CascWC3(root)
    data_slk = casc.read_wc3(r"units\unitdata.slk")
    balance_slk = casc.read_wc3(r"units\unitbalance.slk")
    strings = []
    for locale in ("zhcn", "enus", "zhtw"):
        found = []
        for name in UNIT_STRINGS:
            internal = (
                r"war3.w3mod:_locales\%s.w3mod:units\%s"
                % (locale, name)
            )
            if internal.lower() in casc.file_set:
                found.append(casc.read_data(internal))
        if found:
            strings = found
            break
    return data_slk, balance_slk, strings


def main():
    casc_inputs = read_casc_inputs()
    if casc_inputs is not None:
        data_slk, bal_slk, string_files = casc_inputs
    else:
        data_slk_path = os.path.join(LEGACY_GAME_UNITS, "unitdata.slk")
        bal_slk_path = os.path.join(LEGACY_GAME_UNITS, "unitbalance.slk")
        if not os.path.isfile(data_slk_path):
            print("未找到 unitdata.slk（CASC 与旧版解包目录均不可用）")
            return 1
        data_slk = data_slk_path
        bal_slk = bal_slk_path
        string_files = [
            os.path.join(LEGACY_GAME_UNITS, name)
            for name in UNIT_STRINGS
            if os.path.isfile(os.path.join(LEGACY_GAME_UNITS, name))
        ]

    ids = parse_slk_col(data_slk, 1)  # 单位 ID 列表
    armor = parse_slk_col(bal_slk, 34)  # defType 护甲类型

    names = {}
    for source in string_files:
        for k, v in parse_strings(source).items():
            names[k] = v

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "_unitids.txt")
    n = 0
    with open(out, "w", encoding="utf-8") as fh:
        for uid in sorted(ids):
            fh.write("%s\t%s\t%s\n" % (uid, names.get(uid, ""), armor.get(uid, "")))
            n += 1
    print("wrote %s: %d 单位" % (out, n))

    from collections import Counter
    c = Counter(armor.get(u, "") for u in ids)
    for k, v in c.most_common():
        print("  %-12s %d" % (k or "(无)", v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
