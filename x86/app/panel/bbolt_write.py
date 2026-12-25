import struct

PAGE_SIZE = 4096
MAGIC = 0xED0CDAED
VERSION = 2
NO_FREELIST = 0xFFFFFFFFFFFFFFFF


def fnv64a(buf):
    h = 0xCBF29CE484222325
    for x in buf:
        h ^= x
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _leaf_page(pgid, items, flags=0x02):
    n = len(items)
    elems = b""
    blob = b""
    acc = 0
    for i, it in enumerate(items):
        eflags, k, v = it if len(it) == 3 else (0, it[0], it[1])
        pos = (n - i) * 16 + acc
        elems += struct.pack("<IIII", eflags, pos, len(k), len(v))
        blob += k + v
        acc += len(k) + len(v)
    total = 16 + len(elems) + len(blob)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    overflow = pages - 1
    body = struct.pack("<QHHI", pgid, flags, n, overflow) + elems + blob
    return body + b"\x00" * (pages * PAGE_SIZE - len(body)), pages


def _meta_page(pgid, root, freelist, pgid_next, txid):
    buf = bytearray(PAGE_SIZE)
    struct.pack_into("<Q", buf, 0, pgid)
    struct.pack_into("<H", buf, 8, 0x04)  
    struct.pack_into("<I", buf, 16, MAGIC)
    struct.pack_into("<I", buf, 20, VERSION)
    struct.pack_into("<I", buf, 24, PAGE_SIZE)
    struct.pack_into("<I", buf, 28, 0)
    struct.pack_into("<Q", buf, 32, root)
    struct.pack_into("<Q", buf, 40, 0)          
    struct.pack_into("<Q", buf, 48, freelist)
    struct.pack_into("<Q", buf, 56, pgid_next)
    struct.pack_into("<Q", buf, 64, txid)
    struct.pack_into("<Q", buf, 72, fnv64a(bytes(buf[16:72])))
    return bytes(buf)


def build_db(items):
    device_leaf, device_pages = _leaf_page(3, items)
    bucket_header = struct.pack("<QQ", 3, 0)
    root_leaf, root_pages = _leaf_page(2, [(0x01, b"device", bucket_header)])
    assert root_pages == 1, root_pages

    next_pgid = 3 + device_pages
    freelist_page = struct.pack("<QHHI", next_pgid, 0x10, 0, 0) + b"\x00" * (PAGE_SIZE - 16)

    out = bytearray()
    out += _meta_page(0, 2, next_pgid, next_pgid + 1, 2)
    out += _meta_page(1, 2, next_pgid, next_pgid + 1, 1)
    out += root_leaf
    out += device_leaf
    out += freelist_page
    return bytes(out)


def clear_deleted(raw_db):
    import sys
    import os

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from bbolt_read import Bbolt
    import tempfile

    fd, tmp = tempfile.mkstemp(suffix=".db")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw_db)
        db = Bbolt(tmp)
        items = list(db.bucket_items("device"))
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass

    kept = []
    removed = 0
    for k, v in items:
        token = ""
        try:
            import json
            token = str(json.loads(v.decode("utf-8", "replace")).get("token") or "")
        except Exception:
            token = v.decode("utf-8", "replace")
        if token == "deleted" or token == "":
            removed += 1
            continue
        kept.append((k, v))

    return build_db(kept), removed
