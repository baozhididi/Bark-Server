import hashlib
import hmac
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socketserver
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
from bbolt_read import devices as read_devices


def norm_url(u):
    u = str(u or "").strip().rstrip("/")
    if not u:
        return ""
    if not re.match(r"^https?://", u):
        u = "https://" + u
    return u


def parse_urls(raw):
    if isinstance(raw, (list, tuple)):
        items = raw
    else:
        items = re.split(r"[,，;；\s]+", str(raw or ""))
    out = []
    for it in items:
        u = norm_url(it)
        if u and u not in out:
            out.append(u)
    return out


def _conf():
    conf = {
        "bind": "0.0.0.0",
        "port": 28081,
        "password": "",
        "bark_base": "http://127.0.0.1:28080",
        "db_path": "/var/apps/com.bark.server/var/bark.db",
        "pid_file": "/var/apps/com.bark.server/var/bark.pid",
        "log_file": "/var/apps/com.bark.server/var/bark.log",
        "aliases_file": "",
        "settings_file": "",
        "public_url": "",
        "public_urls": [],
        "bark_port": "28080",
        "bark_bin": "",
        "data_dir": "",
        "app_version": "",
        "socket": "",
        "prefix": "",
        "ipv6": False,
        "password_file": "",
    }
    try:
        with open(os.path.join(BASE_DIR, "config.json"), encoding="utf-8") as f:
            conf.update(json.load(f))
    except FileNotFoundError:
        pass
    for key, env in (("port", "BARK_PANEL_PORT"), ("bind", "BARK_PANEL_BIND"),
                     ("password", "BARK_PANEL_PASSWORD"), ("bark_base", "BARK_BASE"),
                     ("db_path", "BARK_DB_PATH"), ("pid_file", "BARK_PID_FILE"),
                     ("log_file", "BARK_LOG_FILE"), ("aliases_file", "BARK_ALIASES_FILE"),
                     ("public_url", "BARK_PUBLIC_URL"), ("bark_port", "BARK_PORT"),
                     ("bark_bin", "BARK_BIN"), ("data_dir", "BARK_DATA_DIR"),
                     ("app_version", "APP_VERSION"), ("socket", "BARK_PANEL_SOCKET"),
                     ("prefix", "BARK_GATEWAY_PREFIX"), ("ipv6", "BARK_IPV6_LISTEN"),
                     ("password_file", "BARK_PANEL_PASSWORD_FILE")):
        if os.environ.get(env):
            conf[key] = os.environ[env]
    conf["port"] = int(conf["port"])
    conf["ipv6"] = str(conf.get("ipv6", "")).strip().lower() in ("1", "true", "on", "yes", "enable", "enabled")
    if not conf.get("data_dir"):
        conf["data_dir"] = os.path.dirname(conf["db_path"])
    if not conf.get("bark_bin"):
        conf["bark_bin"] = "/var/apps/com.bark.server/target/bin/bark-server"
    if not conf.get("aliases_file"):
        conf["aliases_file"] = os.path.join(os.path.dirname(conf["db_path"]), "aliases.json")
    if not conf.get("settings_file"):
        conf["settings_file"] = os.path.join(os.path.dirname(conf["db_path"]), "settings.json")
    urls = []
    try:
        with open(conf["settings_file"], encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict):
            raw = st.get("public_urls")
            if raw in (None, "", []):
                raw = st.get("public_url")
            urls = parse_urls(raw)
    except (OSError, ValueError):
        pass
    if not urls and conf.get("public_url"):
        urls = parse_urls(conf["public_url"])
    conf["public_urls"] = urls
    conf["public_url"] = urls[0] if urls else ""
    return conf


CONF = _conf()
PROMO_FILE = os.path.join(CONF["data_dir"], "promo_seen")
def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def _read_pid():
    try:
        with open(CONF["pid_file"], encoding="utf-8") as f:
            pid = f.read().strip()
        return pid if pid.isdigit() else ""
    except OSError:
        return ""


def process_info():
    pid = _read_pid()
    if pid and _pid_alive(pid):
        try:
            uptime = max(0, int(time.time() - os.stat(CONF["pid_file"]).st_mtime))
        except OSError:
            uptime = 0
        return {"status": "running", "uptime_seconds": uptime, "restarts": 0,
                "pid": pid, "image": "native"}
    return {"status": "stopped" if pid else "unknown", "uptime_seconds": 0,
            "restarts": 0, "pid": pid, "image": "native"}


LOG_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})\s+INFO\s+(\S+) -> \[(\d+)\]\s+(\S+)\s+(\S+)\s+(\S+)\s+=>\s+(\S+)(?:\s+(.*))?$"
)


def raw_logs(tail=200):
    try:
        with open(CONF["log_file"], "r", encoding="utf-8", errors="replace") as f:
            return "".join(f.readlines()[-tail:])
    except OSError:
        return ""


def parse_logs(limit=60):
    rows = []
    for line in raw_logs(limit * 4).splitlines():
        line = re.sub(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z\s?", "", line.strip())
        m = LOG_RE.match(line)
        if not m:
            continue
        ts, ip, status, method, latency, route, url, body = m.groups()
        if not ("device_key" in route or route == "/push" or route == "/register"):
            continue
        rows.append({"time": ts, "status": int(status), "method": method,
                     "latency": latency, "route": route, "url": url[:200],
                     "body": (body or "")[:300]})
    return rows[-limit:][::-1]
def ping_ms():
    t0 = time.time()
    try:
        with urllib.request.urlopen(CONF["bark_base"] + "/ping", timeout=5) as r:
            r.read()
        return round((time.time() - t0) * 1000, 1)
    except Exception:
        return None


def server_info():
    try:
        with urllib.request.urlopen(CONF["bark_base"] + "/info", timeout=5) as r:
            return json.load(r)
    except Exception:
        return {}


def db_stat():
    try:
        st = os.stat(CONF["db_path"])
        return {"size": st.st_size, "mtime": int(st.st_mtime)}
    except OSError:
        return {"size": 0, "mtime": 0}


def device_list():
    try:
        rows = read_devices(CONF["db_path"])
    except Exception as e:
        return [], str(e)
    aliases = load_aliases()
    groups = {}
    for r in rows:
        groups.setdefault(r["token"], []).append(r["key"])
    out = []
    for r in rows:
        alive = r["token"] not in ("deleted", "")
        tshort = (r["token"][:10] + "…") if alive else "已删除"
        out.append({
            "key": r["key"],
            "name": aliases.get(tshort, ""),
            "token_short": tshort,
            "type": r["type"],
            "updated_at": r["updated_at"],
            "alive": alive,
            "siblings": [k for k in groups.get(r["token"], []) if k != r["key"]],
        })
    return out, None


def load_aliases():
    try:
        with open(CONF["aliases_file"], encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items() if str(v).strip()}
    except (OSError, ValueError):
        pass
    return {}


def save_aliases(aliases):
    path = CONF["aliases_file"]
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(aliases, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def _wait_ping(timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(CONF["bark_base"] + "/ping", timeout=2) as r:
                r.read()
            return True
        except Exception:
            time.sleep(0.3)
    return False


def _stop_bark():
    try:
        pid = int(open(CONF["pid_file"]).read().strip())
    except (OSError, ValueError):
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except OSError:
        return
    for _ in range(40):
        try:
            os.kill(pid, 0)
        except OSError:
            return
        time.sleep(0.25)
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass


def _start_bark():
    log = open(CONF["log_file"], "a", encoding="utf-8")
    host = "[::]" if CONF.get("ipv6") else "0.0.0.0"
    proc = subprocess.Popen(
        [CONF["bark_bin"], "--addr", host + ":" + str(CONF["bark_port"]), "--data", CONF["data_dir"]],
        stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        with open(CONF["pid_file"], "w", encoding="utf-8") as f:
            f.write(str(proc.pid))
    except OSError:
        pass
    return proc.pid


def clear_deleted_devices():
    from bbolt_write import clear_deleted
    _stop_bark()
    with open(CONF["db_path"], "rb") as f:
        raw = f.read()
    new, removed = clear_deleted(raw)
    tmp = CONF["db_path"] + ".tmp"
    with open(tmp, "wb") as f:
        f.write(new)
    os.replace(tmp, CONF["db_path"])
    _start_bark()
    _wait_ping(10)
    return removed


def do_push(payload):
    req = urllib.request.Request(CONF["bark_base"] + "/push",
                                data=json.dumps(payload).encode(), method="POST",
                                headers={"Content-Type": "application/json",
                                         "User-Agent": "bark-panel/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"code": e.code, "message": str(e)}
    except Exception as e:
        return {"code": -1, "message": str(e)}


def lan_ip():
    try:
        import socket as _s
        sk = _s.socket(_s.AF_INET, _s.SOCK_DGRAM)
        try:
            sk.connect(("8.8.8.8", 80))
            return sk.getsockname()[0]
        finally:
            sk.close()
    except Exception:
        return ""


def auth_token():
    pw = CONF.get("password") or ""
    if not pw:
        return ""
    return hashlib.sha256(("bark-panel:" + pw).encode()).hexdigest()[:32]


class Handler(BaseHTTPRequestHandler):
    server_version = "bark-panel/1.2-native"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        raw = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _authed(self):
        tok = auth_token()
        if not tok:
            return True
        return f"bp={tok}" in self.headers.get("Cookie", "") or \
               self.headers.get("X-Panel-Token", "") == tok

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def _base(self):
        pre = (CONF.get("prefix") or "").rstrip("/")
        return pre

    def _file(self, name):
        with open(os.path.join(BASE_DIR, name), "rb") as f:
            raw = f.read()
        base = self._base()
        raw = raw.replace(b"__BASE__", base.encode())
        return self._send(200, raw, "text/html; charset=utf-8")

    def _path(self):
        path = urlparse(self.path).path
        pre = CONF.get("prefix") or ""
        if pre and path.startswith(pre):
            path = path[len(pre):] or "/"
        return path

    def do_GET(self):
        u = urlparse(self.path)
        u = u._replace(path=self._path())
        q = parse_qs(u.query)
        if u.path == "/":
            if not self._authed():
                return self._file("login.html")
            return self._file("index.html")
        if u.path == "/settings":
            if not self._authed():
                return self._file("login.html")
            return self._file("settings.html")
        if u.path == "/login":
            return self._file("login.html")
        if u.path == "/qrcode.min.js":
            with open(os.path.join(BASE_DIR, "qrcode.min.js"), "rb") as f:
                return self._send(200, f.read(), "application/javascript; charset=utf-8",
                                  headers={"Cache-Control": "public, max-age=604800"})
        if u.path == "/isicon.png":
            with open(os.path.join(BASE_DIR, "isicon.png"), "rb") as f:
                return self._send(200, f.read(), "image/png",
                                  headers={"Cache-Control": "public, max-age=604800"})
        if u.path in ("/logo.png", "/favicon.ico", "/apple-touch-icon.png"):
            with open(os.path.join(BASE_DIR, "logo.png"), "rb") as f:
                return self._send(200, f.read(), "image/png",
                                  headers={"Cache-Control": "public, max-age=604800"})
        if u.path.startswith("/api/"):
            if not self._authed():
                return self._send(401, {"error": "unauthorized"})
            if u.path == "/api/overview":
                devs, err = device_list()
                return self._send(200, {"container": process_info(), "ping_ms": ping_ms(),
                                        "info": server_info(), "db": db_stat(),
                                        "devices": len(devs), "db_error": err,
                                        "public_url": CONF.get("public_url") or "",
                                        "public_urls": CONF.get("public_urls") or [],
                                        "lan_ip": lan_ip(),
                                        "bark_port": CONF.get("bark_port") or "28080",
                                        "ipv6_listen": bool(CONF.get("ipv6")),
                                        "app_version": CONF.get("app_version") or "",
                                        "bark_base": CONF.get("bark_base") or "",
                                        "promo": not os.path.exists(PROMO_FILE),
                                        "now": int(time.time())})
            if u.path == "/api/devices":
                devs, err = device_list()
                return self._send(200, {"devices": devs, "error": err})
            if u.path == "/api/logs":
                limit = min(200, int(q.get("limit", ["60"])[0]))
                return self._send(200, {"logs": parse_logs(limit)})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        u = u._replace(path=self._path())
        body = self._body()
        if u.path == "/api/login":
            if not CONF.get("password"):
                return self._send(200, {"ok": True})
            if hmac.compare_digest(str(body.get("password", "")), CONF["password"]):
                return self._send(200, {"ok": True},
                                  headers={"Set-Cookie": f"bp={auth_token()}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000"})
            time.sleep(0.4)
            return self._send(403, {"ok": False, "error": "密码不对"})
        if u.path == "/api/logout":
            return self._send(200, {"ok": True}, headers={"Set-Cookie": "bp=; Path=/; Max-Age=0"})
        if u.path.startswith("/api/"):
            if not self._authed():
                return self._send(401, {"error": "unauthorized"})
            if u.path == "/api/promo_seen":
                try:
                    with open(PROMO_FILE, "w", encoding="utf-8") as f:
                        f.write("1")
                except OSError:
                    return self._send(500, {"error": "保存失败"})
                return self._send(200, {"ok": True})
            if u.path == "/api/settings":
                raw = body.get("public_urls")
                if raw is None:
                    raw = body.get("public_url")
                urls = parse_urls(raw)
                try:
                    with open(CONF["settings_file"], "w", encoding="utf-8") as f:
                        json.dump({"public_url": urls[0] if urls else "", "public_urls": urls},
                                  f, ensure_ascii=False)
                except OSError:
                    return self._send(500, {"error": "保存失败"})
                CONF["public_urls"] = urls
                CONF["public_url"] = urls[0] if urls else ""
                return self._send(200, {"ok": True, "public_url": CONF["public_url"],
                                        "public_urls": urls})

            if u.path == "/api/password":
                old = str(body.get("old_password") or "")
                new = str(body.get("new_password") or "")
                if CONF.get("password") and not hmac.compare_digest(old, CONF["password"]):
                    time.sleep(0.4)
                    return self._send(403, {"error": "当前密码不对"})
                if len(new) < 6:
                    return self._send(400, {"error": "新密码至少 6 位"})
                if len(new) > 64:
                    return self._send(400, {"error": "新密码太长了（最多 64 位）"})
                pf = CONF.get("password_file") or ""
                if pf:
                    try:
                        fd = os.open(pf, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                        with os.fdopen(fd, "w", encoding="utf-8") as f:
                            f.write(new)
                        os.chmod(pf, 0o600)
                    except OSError:
                        return self._send(500, {"error": "保存失败"})
                CONF["password"] = new
                return self._send(200, {"ok": True})
            if u.path == "/api/clear_deleted":
                try:
                    removed = clear_deleted_devices()
                except Exception as e:
                    return self._send(500, {"error": str(e)})
                return self._send(200, {"ok": True, "removed": removed})
            if u.path == "/api/rename":
                token = str(body.get("token") or "").strip()
                name = str(body.get("name") or "").strip()
                if not token:
                    return self._send(400, {"error": "缺少设备标识"})
                if len(name) > 60:
                    return self._send(400, {"error": "名字太长了"})
                aliases = load_aliases()
                if name:
                    aliases[token] = name
                else:
                    aliases.pop(token, None)
                if not save_aliases(aliases):
                    return self._send(500, {"error": "保存失败"})
                return self._send(200, {"ok": True, "aliases": aliases})
            if u.path == "/api/push":
                keys = body.get("device_keys") or ([body["device_key"]] if body.get("device_key") else [])
                if not keys:
                    return self._send(400, {"error": "没有选设备"})
                results = []
                for k in keys:
                    p = {"device_key": k, "body": body.get("body") or "测试推送"}
                    for f in ("title", "subtitle", "sound", "group", "icon", "level", "url", "badge"):
                        if body.get(f) not in (None, ""):
                            p[f] = body[f]
                    results.append({"key": k, "result": do_push(p)})
                return self._send(200, {"results": results})
        return self._send(404, {"error": "not found"})


class ThreadingUnixHTTPServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def get_request(self):
        request, _ = super().get_request()
        return request, ("local", 0)


def main():
    import threading

    sock = CONF.get("socket") or ""
    if sock:
        try:
            os.unlink(sock)
        except OSError:
            pass
        unix_srv = ThreadingUnixHTTPServer(sock, Handler)
        try:
            os.chmod(sock, 0o660)
        except OSError:
            pass
        threading.Thread(target=unix_srv.serve_forever, daemon=True).start()
        print(f"bark-panel listening on {sock}", flush=True)

    srv = ThreadingHTTPServer((CONF["bind"], CONF["port"]), Handler)
    print(f"bark-panel listening on http://{CONF['bind']}:{CONF['port']} "
          f"(db={CONF['db_path']}, auth={'on' if CONF.get('password') else 'off'})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
