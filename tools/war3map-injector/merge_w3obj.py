"""合并多个 war3map.w3t / w3a 文件（保留所有原版+自定义条目，按 newId 去重）。

用法:
    python merge_w3obj.py <输出> <输入1> <输入2> [...]

自动探测格式:
  w3a/w3q: modId(4)+type(4)+level(4)+column(4)+value+endMarker(4)
  w3d:     v1 无等级列；v2/v3 同 w3a/w3q
  w3t/w3u/w3h/w3b: modId(4)+type(4)+value+endMarker(4)

对象文件版本 3（Reforged）在每个对象的 IDs 后增加“套装”层：
  setCount(4) + [setFlag(4) + modCount(4) + mods...]
合并时保留现有 v3 套装边界；旧模板的 v2 条目转成一个标准套装。
"""
import os
import re
import struct
import sys

HAS_LEVEL_COLUMN = {"w3a", "w3q"}


def uses_levels(data: bytes, extension: str) -> bool:
    ext = extension.lower().lstrip(".")
    if ext == "w3d":
        if len(data) < 4:
            raise ValueError("short w3d object data")
        return struct.unpack_from("<i", data, 0)[0] >= 2
    return ext in HAS_LEVEL_COLUMN


def resolve_trigstr(data: bytes, extension: str, strings: dict[int, str]) -> bytes:
    """Resolve string-field ``TRIGSTR_nnn`` references inside object data."""
    version = struct.unpack_from("<i", data, 0)[0]
    has_lc = uses_levels(data, extension)
    if version not in (1, 2, 3):
        raise ValueError("bad version %d" % version)
    output = bytearray()
    offset = 0

    def take(size: int) -> bytes:
        nonlocal offset
        if size < 0 or offset + size > len(data):
            raise ValueError("object data ends inside a field")
        value = data[offset:offset + size]
        output.extend(value)
        offset += size
        return value

    def resolve_string(raw: bytes) -> bytes:
        text = raw.decode("utf-8", "surrogateescape")

        def replace(match: re.Match[str]) -> str:
            return strings.get(int(match.group(1)), match.group(0))

        resolved = re.sub(r"TRIGSTR_0*(\d+)", replace, text)
        return resolved.encode("utf-8", "surrogateescape")

    take(8)
    original_count = struct.unpack_from("<i", data, 4)[0]

    def read_entry() -> None:
        nonlocal offset
        take(8)
        if version >= 3:
            set_count = struct.unpack_from("<i", data, offset)[0]
            take(4)
            if set_count < 0:
                raise ValueError("negative set count")
            counts = []
            for _ in range(set_count):
                _flag, count = struct.unpack_from("<ii", data, offset)
                take(8)
                if count < 0:
                    raise ValueError("negative modification count")
                counts.append(count)
        else:
            count = struct.unpack_from("<i", data, offset)[0]
            take(4)
            if count < 0:
                raise ValueError("negative modification count")
            counts = [count]
        for count in counts:
            for _ in range(count):
                take(4)
                value_type = struct.unpack_from("<i", data, offset)[0]
                take(4)
                if has_lc:
                    take(8)
                if value_type in (0, 1, 2):
                    take(4)
                elif value_type == 3:
                    end = data.find(b"\x00", offset)
                    if end < 0:
                        raise ValueError("unterminated string field")
                    raw = data[offset:end]
                    output.extend(resolve_string(raw) + b"\x00")
                    offset = end + 1
                else:
                    raise ValueError("bad value type %d" % value_type)
                take(4)

    for _ in range(original_count):
        read_entry()
    custom_count = struct.unpack_from("<i", data, offset)[0]
    take(4)
    if custom_count < 0:
        raise ValueError("negative custom count")
    for _ in range(custom_count):
        read_entry()
    # Preserve any tolerated trailing zero padding.
    output.extend(data[offset:])
    return bytes(output)


def read_all(path):
    d = open(path, "rb").read()
    ext = path.rsplit(".", 1)[-1].lower()
    off = 0
    ver = struct.unpack_from("<i", d, off)[0]; off += 4
    has_lc = uses_levels(d, ext)
    if ver not in (1, 2, 3):
        raise ValueError("bad version %d" % ver)
    orig_n = struct.unpack_from("<i", d, off)[0]; off += 4

    def read_entry(off):
        start = off
        off += 4  # old
        off += 4  # new
        if ver >= 3:
            set_count = struct.unpack_from("<i", d, off)[0]; off += 4
            if set_count < 0 or set_count > (len(d) - off) // 8:
                raise ValueError("bad set count %d at off %d" % (set_count, off - 4))
            counts = []
            for _ in range(set_count):
                _flag, n = struct.unpack_from("<ii", d, off); off += 8
                if n < 0:
                    raise ValueError("bad mod count %d at off %d" % (n, off - 4))
                counts.append(n)
        else:
            counts = [struct.unpack_from("<i", d, off)[0]]
            off += 4
        for n in counts:
            for _ in range(n):
                off += 4  # mid
                t = struct.unpack_from("<i", d, off)[0]; off += 4
                if has_lc:
                    off += 8  # level, column
                if t == 0:
                    off += 4
                elif t in (1, 2):
                    off += 4
                elif t == 3:
                    e = d.find(b"\x00", off)
                    if e < 0:
                        raise ValueError("unterminated string at off %d" % off)
                    off = e + 1
                else:
                    raise ValueError("bad type %d at off %d" % (t, off - 4))
                off += 4  # endMarker
                if off > len(d):
                    raise ValueError("entry runs past end at off %d" % off)
        return d[start:off], off

    orig = []
    for _ in range(orig_n):
        e, off = read_entry(off)
        orig.append(e)
    cust_n = struct.unpack_from("<i", d, off)[0]; off += 4
    cust = []
    for _ in range(cust_n):
        e, off = read_entry(off)
        cust.append(e)
    if off != len(d) and d[off:].strip(b"\x00"):
        raise ValueError("trailing %d bytes" % (len(d) - off))
    return ver, orig, cust


def _legacy_entry_to_v3(entry):
    """v1/v2 entry -> v3 entry with one set carrying all modifications."""
    if len(entry) < 12:
        raise ValueError("short object entry")
    count = struct.unpack_from("<I", entry, 8)[0]
    return entry[:8] + struct.pack("<III", 1, 0, count) + entry[12:]


def _doctor_objects():
    try:
        from doctor.data import objects
    except ImportError:
        root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)
        )))
        doctor = os.path.join(
            root, "tools", "_devos-map-doctor",
            "devos-map-doctor-main",
        )
        if doctor not in sys.path:
            sys.path.insert(0, doctor)
        from doctor.data import objects
    return objects


def _merge_w3d_files(out, inputs, override_ids):
    objects = _doctor_objects()
    all_orig = []
    all_cust = []
    seen_orig = set()
    seen_cust = set()
    overrides = {}
    override_ids = set(override_ids or ())
    out_version = 1
    for path in inputs:
        if not os.path.exists(path):
            continue
        with open(path, "rb") as stream:
            data = stream.read()
        version, entries_in, _consumed = objects.read_objects_bytes(
            data,
            None,
            fname=path,
            with_end=False,
        )
        out_version = max(out_version, version)
        for table, old_id, new_id, mods in entries_in:
            is_original = table == 0
            ident = new_id.replace("\0", "")
            if ident in override_ids:
                overrides[ident] = (
                    is_original,
                    version,
                    (table, old_id, new_id, mods),
                )
                continue
            key = (old_id, new_id) if is_original else new_id
            seen = seen_orig if is_original else seen_cust
            target = all_orig if is_original else all_cust
            if key in seen:
                continue
            seen.add(key)
            target.append((version, (table, old_id, new_id, mods)))
    for _ident, (is_original, version, entry) in overrides.items():
        if is_original:
            all_orig.append((version, entry))
        else:
            all_cust.append((version, entry))
    entries = []
    for version, entry in all_orig + all_cust:
        table, old_id, new_id, mods = entry
        if out_version >= 3 and version < 3:
            mods = objects.Mods(mods)
            mods.item_sets = [(0, len(mods))]
        entries.append((table, old_id, new_id, mods))
    with open(out, "wb") as stream:
        stream.write(objects.write_objects_bytes(
            out_version,
            entries,
            out_version >= 2,
        ))
    return len(all_orig), len(all_cust)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    out = sys.argv[1]
    inputs = sys.argv[2:]

    n_orig, n_cust = merge_files(out, inputs)
    print("merged %d orig + %d custom -> %s" % (n_orig, n_cust, out))
    return 0


def merge_files(out, inputs, override_ids=None):
    """合并多个同类对象数据文件，**保留 orig / custom 两段**。

    ⚠ 老版本把所有条目拍平成 custom 段（origCount=0），那会把目标图里
    "修改原版对象" 的条目变成 "自定义对象"，等于把它的数值改动弄坏 ——
    往别的图移植时必须保留分段。去重键：orig 段用 oldId+newId，custom 段用 newId。
    """
    out_ext = os.path.splitext(out)[1].lower().lstrip(".")
    if out_ext == "w3d":
        return _merge_w3d_files(out, inputs, override_ids)
    all_orig, all_cust = [], []
    seen_orig, seen_cust = set(), set()
    overrides = {}
    override_ids = set(override_ids or ())
    out_version = 2
    for p in inputs:
        if not os.path.exists(p):
            continue
        ver, orig, cust = read_all(p)
        if ver >= 3:
            out_version = 3
        for e in orig:
            new_id = e[4:8].decode("latin-1").replace("\0", "")
            if new_id in override_ids:
                overrides[new_id] = (True, ver, e)
                continue
            key = e[0:8]
            if key in seen_orig:
                continue
            seen_orig.add(key)
            all_orig.append((ver, e))
        for e in cust:
            new_id = e[4:8].decode("latin-1").replace("\0", "")
            if new_id in override_ids:
                overrides[new_id] = (False, ver, e)
                continue
            key = e[4:8]
            if key in seen_cust:
                continue
            seen_cust.add(key)
            all_cust.append((ver, e))
    for _new_id, (is_original, ver, entry) in overrides.items():
        if is_original:
            all_orig.append((ver, entry))
        else:
            all_cust.append((ver, entry))
    data = struct.pack("<ii", out_version, len(all_orig))
    for ver, e in all_orig:
        data += _legacy_entry_to_v3(e) if out_version >= 3 and ver < 3 else e
    data += struct.pack("<i", len(all_cust))
    for ver, e in all_cust:
        data += _legacy_entry_to_v3(e) if out_version >= 3 and ver < 3 else e
    open(out, "wb").write(data)
    return len(all_orig), len(all_cust)


if __name__ == "__main__":
    sys.exit(main())
