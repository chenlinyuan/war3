"""Manually inject item-browser script into a map whose war3map.j contains
multiple 'endglobals' substrings (YDWE comment markers), which breaks HKE's
naive 注入脚本 (it inserts f.j once per 'endglobals' occurrence -> 15 copies).

Approach:
  1. Extract the map's war3map.j (via HKE 分析文件 -> 解压文件)
  2. Insert g.j content into the globals block (after the map's constant decls,
     before endglobals)
  3. Insert f.j content right after the REAL 'endglobals' line
  4. Insert 'call IB_Init()' at the start of function main
  5. Replace war3map.j via HKE 添加/替换文件, then recompress

Usage:
    python inject_script_manual.py <map> <script_dir>
"""
import ctypes, os, sys, time, re
from ctypes import wintypes
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inject_map as im

user32 = ctypes.windll.user32
WM_CLOSE = 0x0010
LB_GETCOUNT = 0x018B
LB_GETTEXT = 0x0189
LB_SETCURSEL = 0x0186

HERE = os.path.dirname(os.path.abspath(__file__))

JASS_FUNCTION_HEADER_RE = re.compile(
    r"^function\s+([A-Za-z_][A-Za-z0-9_]*)\s+takes\s+"
    r"(.*?)\s+returns\s+[A-Za-z_][A-Za-z0-9_]*\s*$"
)
JASS_GLOBAL_DECL_RE = re.compile(
    r"^\s*(?:constant\s+)?(\w+)(\s+array)?\s+"
    r"([A-Za-z_][A-Za-z0-9_]*)\b"
)
JASS_LOCAL_DECL_RE = re.compile(
    r"^\s*local\s+(\w+)(\s+array)?\s+"
    r"([A-Za-z_][A-Za-z0-9_]*)\b"
)
JASS_TOKEN_RE = re.compile(
    r'"(?:\\.|[^"\\])*"|//[^\r\n]*|[A-Za-z_][A-Za-z0-9_]*'
)


def get_lb_item(lb, idx):
    buf = ctypes.create_unicode_buffer(512)
    user32.SendMessageW(lb, LB_GETTEXT, idx, buf)
    return buf.value


def find_main():
    return im.find_window(im.MAIN_TITLE)


def extract_script(main, base_dir):
    b = im.find_child(main, "TButton", "分析文件")
    im.click_real(b[0]); time.sleep(10); im.handle_popups()
    lbs = im.find_child(main, "TListBox")
    lb = lbs[0]
    cnt = user32.SendMessageW(lb, LB_GETCOUNT, 0, 0)
    idx = -1
    for i in range(cnt):
        if "war3map.j" in get_lb_item(lb, i).lower():
            idx = i; break
    if idx < 0:
        raise RuntimeError("列表中没有 war3map.j")
    user32.SendMessageW(lb, LB_SETCURSEL, idx, 0); time.sleep(0.5)
    b = im.find_child(main, "TButton", "解压文件")
    im.click_real(b[0]); time.sleep(4); im.handle_popups(); time.sleep(2)
    found = None
    for root, dirs, files in os.walk(base_dir):
        for fn in files:
            if fn.lower() == "war3map.j":
                p = os.path.join(root, fn)
                if os.path.getmtime(p) > time.time() - 180:
                    found = p
    return found


def replace_file(main, script_path):
    b = im.find_child(main, "TButton", "添加/替换文件")
    im.click_real(b[0]); time.sleep(2); im.handle_popups()
    dlg = None
    for _ in range(20):
        for dh, dt in im.list_dialogs():
            dlg = dh; break
        if dlg:
            break
        time.sleep(0.5)
    if not dlg:
        raise RuntimeError("未出现文件选择对话框")
    edit = im.find_child(dlg, "Edit")
    user32.SendMessageW(edit[0], 0x000C, 0, ctypes.c_wchar_p(script_path))
    time.sleep(0.5)
    ob = im.find_child(dlg, "Button", "打开(&O)") or im.find_child(dlg, "Button", "打开")
    im.click_real(ob[0]); time.sleep(2); im.handle_popups(); time.sleep(1)


def normalize_timer_callbacks(text):
    return text.replace(
        "call TimerStart(t, duration, false, null)",
        "call TimerStart(t, duration, false, function DoNothing)",
    )


def normalize_inventory_limits(text):
    text = text.replace(
        "exitwhen index >= bj_MAX_INVENTORY",
        "exitwhen index >= 6",
    )
    lines = text.splitlines(keepends=True)
    block_start = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("function "):
            block_start = index
        elif stripped == "endfunction" and block_start is not None:
            block = lines[block_start : index + 1]
            uses_standard_slots = any(
                "UnitItemInSlot" in item
                for item in block
            )
            if uses_standard_slots:
                for item_index in range(block_start, index + 1):
                    lines[item_index] = re.sub(
                        r"(\bbj_forLoop[AB]IndexEnd\s*=\s*)10\b",
                        r"\g<1>6",
                        lines[item_index],
                    )
            block_start = None
    return "".join(lines)


def _jass_global_types(orig_bytes):
    text = orig_bytes.decode("latin-1").replace("\r\n", "\n").replace("\r", "\n")
    result = {}
    in_globals = False
    for line in text.split("\n"):
        stripped = line.strip()
        if not in_globals:
            if stripped == "globals":
                in_globals = True
            continue
        if stripped == "endglobals":
            break
        match = JASS_GLOBAL_DECL_RE.match(line)
        if match:
            name = match.group(3)
            result[name] = (
                match.group(1).casefold(),
                bool(match.group(2)),
            )
    return result


def _jass_parameter_declarations(text):
    declarations = []
    if not text.strip() or text.strip().casefold() == "nothing":
        return declarations
    for part in text.split(","):
        fields = part.strip().split()
        if len(fields) >= 2:
            declarations.append(
                (fields[-2].casefold(), False, fields[-1])
            )
    return declarations


def rename_injected_global_shadows(
    orig_bytes,
    gj_bytes,
    fj_bytes,
    mj_bytes=b"",
):
    """Rename incompatible locals in injected functions only.

    pjass rejects later uses of a map global after an injected local with the
    same name shadows it with another type. The map's own source is left
    untouched; only parameters and locals inside injected function blocks are
    namespaced.
    """
    global_types = _jass_global_types(orig_bytes)
    if not global_types:
        return fj_bytes
    original_tokens = set(
        JASS_TOKEN_RE.findall(
            orig_bytes.decode("latin-1")
        )
    )
    injected_tokens = set(
        JASS_TOKEN_RE.findall(
            gj_bytes.decode("latin-1")
        )
    )
    injected_tokens.update(
        JASS_TOKEN_RE.findall(
            fj_bytes.decode("latin-1")
        )
    )
    injected_tokens.update(
        JASS_TOKEN_RE.findall(
            mj_bytes.decode("latin-1")
        )
    )
    reserved = original_tokens | injected_tokens
    counter = 0
    text = fj_bytes.decode("latin-1").replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    output = []
    index = 0
    while index < len(lines):
        header = JASS_FUNCTION_HEADER_RE.match(lines[index])
        if not header:
            output.append(lines[index])
            index += 1
            continue
        end = index + 1
        while end < len(lines) and lines[end].strip() != "endfunction":
            end += 1
        if end >= len(lines):
            output.extend(lines[index:])
            break
        block_lines = lines[index:end + 1]
        declarations = _jass_parameter_declarations(header.group(2))
        for line in block_lines[1:-1]:
            local = JASS_LOCAL_DECL_RE.match(line)
            if local:
                declarations.append(
                    (
                        local.group(1).casefold(),
                        bool(local.group(2)),
                        local.group(3),
                    )
                )
        replacements = {}
        for local_type, is_array, name in declarations:
            global_decl = global_types.get(name)
            if global_decl is None or global_decl == (
                local_type,
                is_array,
            ):
                continue
            counter += 1
            replacement = "ALASLocal%d_%s" % (counter, name)
            while replacement in reserved:
                counter += 1
                replacement = "ALASLocal%d_%s" % (counter, name)
            reserved.add(replacement)
            replacements[name] = replacement
        block = "\n".join(block_lines)
        if replacements:
            block = JASS_TOKEN_RE.sub(
                lambda match: replacements.get(
                    match.group(0),
                    match.group(0),
                ),
                block,
            )
        output.extend(block.split("\n"))
        index = end + 1
    return "\n".join(output).encode("latin-1")


def build_script(orig_bytes, gj_bytes, fj_bytes, mj_bytes, defer_init=True):
    """把 g.j/f.j/m.j 各插一次到 orig 里，返回新脚本。

    defer_init=True（默认）: **入口调用不放 main 的第一行**，而是包成
      `call TimerStart(CreateTimer(), 0.0, false, function XXX)`
      —— 让模块初始化跑在**自己的线程**里。原因（2026-10-10 战役黑屏）：
      过场章的 main 里塞着建单位/镜头/InitBlizzard/YDWE 系统/200KB 触发器注册，
      全在同一个线程；入口放在第一行时，模块里任何异常或线程操作数超限都会
      让 main 后半段（InitCustomTriggers / RunInitializationTriggers）跑不完，
      结果"进去一片黑"。放到 0 秒定时器里最稳。
    """
    text = orig_bytes.decode("latin-1")
    # Some custom maps use classic bare-CR line endings.  Splitting only on LF
    # leaves the entire globals block as one line and hides ``endglobals``.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    # find the real endglobals line (first line that is exactly 'endglobals')
    eg_idx = None
    for i, ln in enumerate(lines):
        if ln.strip() == "endglobals":
            eg_idx = i
            break
    if eg_idx is None:
        raise RuntimeError("找不到 endglobals")

    fj_bytes = rename_injected_global_shadows(
        orig_bytes,
        gj_bytes,
        fj_bytes,
        mj_bytes,
    )
    g_block = gj_bytes.decode("latin-1").rstrip("\n").split("\n")
    f_block = fj_bytes.decode("latin-1").rstrip("\n").split("\n")
    m_lines = mj_bytes.decode("latin-1").rstrip("\n").split("\n")
    if defer_init:
        out_lines = []
        for ln in m_lines:
            s = ln.strip()
            m = re.match(r"^call\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*\)$", s)
            if m:
                out_lines.append("call TimerStart(CreateTimer(), 0.0, false, function %s)"
                                 % m.group(1))
                continue
            out_lines.append(ln)
        m_block = out_lines
    else:
        m_block = m_lines

    # insert g.j before endglobals
    new_lines = lines[:eg_idx] + g_block + lines[eg_idx:]
    eg_idx2 = None
    for i, ln in enumerate(new_lines):
        if ln.strip() == "endglobals":
            eg_idx2 = i
            break
    # insert f.j before the first function, after any platform-specific native
    # declarations that this map puts after endglobals.
    first_function = None
    for i in range(eg_idx2 + 1, len(new_lines)):
        if new_lines[i].lstrip().startswith("function "):
            first_function = i
            break
    if first_function is None:
        raise RuntimeError("endglobals 后找不到函数声明")
    new_lines = new_lines[:first_function] + [""] + f_block + new_lines[first_function:]

    out = "\n".join(new_lines)
    mm = re.search(r"(function main takes nothing returns nothing[^\n]*\n)", out)
    if not mm:
        raise RuntimeError("找不到 function main")
    # JASS 规定 local 声明必须在函数体所有语句之前。入口调用要是直接插在
    # `function main ...` 的下一行，只要 main 里有 `local xxx yy`，脚本立刻变语法错误
    # （2026-10-11 战役序章：游戏报"找不到地图或者损毁"）。所以插到最后一个前导 local 之后。
    head = out[:mm.end()]
    segs = out[mm.end():].split("\n")
    last_local = -1
    i = 0
    while i < len(segs):
        s = segs[i].strip()
        if s.startswith("local ") or s.startswith("local\t"):
            last_local = i
        elif s == "" or s.startswith("//"):
            pass
        else:
            break
        i += 1
    ins = last_local + 1 if last_local >= 0 else 0
    block = ["    " + l.strip() for l in m_block if l.strip()]
    out = head + "\n".join(segs[:ins] + block + segs[ins:])
    out = normalize_timer_callbacks(out)
    out = normalize_inventory_limits(out)
    new_bytes = out.encode("latin-1")
    # 构建期门禁：注入后的脚本不能出现新的编译错误（否则游戏直接载入失败）
    if os.environ.get("SKIP_PJASS_GATE") != "1":
        import jass_gate
        ok, note = jass_gate.check(orig_bytes, new_bytes)
        print("    脚本门禁: %s" % note, flush=True)
        if not ok:
            raise RuntimeError("脚本注入后 pjass 校验不通过，拒绝写出: %s" % note)
    return new_bytes


def main():
    map_path = os.path.abspath(sys.argv[1])
    script_dir = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else \
        os.path.join(HERE, "..", "..", "scripts", "item-browser")
    gj = open(os.path.join(script_dir, "g.j"), "rb").read()
    fj = open(os.path.join(script_dir, "f.j"), "rb").read()
    mj = open(os.path.join(script_dir, "m.j"), "rb").read()

    # backup
    if not os.path.exists(map_path + ".bak"):
        im.shutil.copy2(map_path, map_path + ".bak")

    im.subprocess.Popen([im.TOOL], cwd=im.TOOL_DIR)
    for _ in range(20):
        time.sleep(0.5)
        if find_main():
            break
    h = find_main()
    im.open_map_via_button(h, map_path)
    print("标题:", im.get_text(h), flush=True)

    base_dir = os.path.dirname(map_path)
    extracted = extract_script(h, base_dir)
    if not extracted:
        print("未找到解压脚本"); return 1
    print("解压:", extracted, os.path.getsize(extracted), flush=True)

    orig = open(extracted, "rb").read()
    new = build_script(orig, gj, fj, mj)
    rep = os.path.join(HERE, "_rep")
    os.makedirs(rep, exist_ok=True)
    rp = os.path.join(rep, "war3map.j")
    open(rp, "wb").write(new)
    print("写出:", rp, len(new), flush=True)

    replace_file(h, rp)
    print("已替换", flush=True)

    b = im.find_child(h, "TButton", "重压缩")
    im.click_real(b[0]); time.sleep(8); im.handle_popups()
    user32.PostMessageW(h, WM_CLOSE, 0, 0); time.sleep(1)
    im.subprocess.run(["taskkill", "/IM", "HkeW3mModifier2.0.exe", "/F"], capture_output=True)
    print("完成", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
