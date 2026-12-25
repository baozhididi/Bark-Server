import struct, sys, json

LEAF = 0x02
BRANCH = 0x01
META = 0x04
FREELIST = 0x10


class Bbolt:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.data = self.f.read()
        self.page_size = 4096
        meta = self._read_meta()
        self.page_size = meta["page_size"]
        self.root = meta["root"]

    def _read_meta(self):
        best = None
        for i in (0, 1):
            off = i * 4096
            if len(self.data) < off + 80:
                continue
            magic, version, page_size, flags = struct.unpack_from("<IIII", self.data, off + 16)
            if magic != 0xED0CDAED:
                continue
            root = struct.unpack_from("<Q", self.data, off + 32)[0]
            txid = struct.unpack_from("<Q", self.data, off + 64)[0]
            cand = {"page_size": page_size, "root": root, "txid": txid}
            if best is None or cand["txid"] > best["txid"]:
                best = cand
        if best is None:
            raise ValueError("not a bbolt database")
        return best

    def _page(self, pgid):
        off = pgid * self.page_size
        pid, flags, count, overflow = struct.unpack_from("<QHHI", self.data, off)
        start = off + 16
        end = off + (overflow + 1) * self.page_size
        return flags, count, start, end

    def _leaf_items(self, pgid):
        flags, count, start, end = self._page(pgid)
        return self._parse_leaf(self.data, start, count)

    @staticmethod
    def _parse_leaf(buf, start, count):
        out = []
        for i in range(count):
            eoff = start + i * 16
            eflags, pos, ksize, vsize = struct.unpack_from("<IIII", buf, eoff)
            kstart = eoff + pos
            k = buf[kstart:kstart + ksize]
            v = buf[kstart + ksize:kstart + ksize + vsize]
            out.append((k, v))
        return out

    def _branch_children(self, pgid):
        flags, count, start, end = self._page(pgid)
        out = []
        for i in range(count):
            eoff = start + i * 16
            pos, ksize, cpgid = struct.unpack_from("<IIQ", self.data, eoff)
            out.append(cpgid)
        return out

    def walk(self, pgid):
        flags, count, start, end = self._page(pgid)
        if flags & LEAF:
            for kv in self._leaf_items(pgid):
                yield kv
        elif flags & BRANCH:
            for child in self._branch_children(pgid):
                yield from self.walk(child)
        else:
            raise ValueError(f"unexpected page flags {flags:#x} at pgid {pgid}")

    def inline_or_sub(self, value):
        root, seq = struct.unpack_from("<QQ", value, 0)
        if root == 0:
            return value[16:], True
        return root, False

    def buckets(self):
        out = {}
        for k, v in self.walk(self.root):
            name = k.decode("utf-8", "replace")
            payload, inline = self.inline_or_sub(v)
            out[name] = ("inline" if inline else "root", payload)
        return out

    def bucket_items(self, name):
        b = self.buckets().get(name)
        if not b:
            return []
        kind, payload = b
        if kind == "root":
            return list(self.walk(payload))
        pid, flags, count, overflow = struct.unpack_from("<QHHI", payload, 0)
        return self._parse_leaf(payload, 16, count)


def devices(path):
    db = Bbolt(path)
    out = []
    for k, v in db.bucket_items("device"):
        try:
            rec = json.loads(v.decode("utf-8"))
        except Exception:
            continue
        out.append({
            "key": k.decode("utf-8", "replace"),
            "token": rec.get("token", ""),
            "type": rec.get("type", ""),
            "updated_at": rec.get("updated_at", 0),
        })
    out.sort(key=lambda x: x["updated_at"], reverse=True)
    return out


if __name__ == "__main__":
    p = sys.argv[1] if len(sys.argv) > 1 else \
        "/var/apps/com.bark.server/var/bark.db"
    print(json.dumps(devices(p), indent=1, ensure_ascii=False))
