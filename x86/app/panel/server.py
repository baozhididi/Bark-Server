import hashlib
import hmac
import json
import os
import re
import signal
import subprocess
import sys
import threading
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
        "mcp_file": "",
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
                     ("log_file", "BARK_LOG_FILE"), ("mcp_file", "BARK_MCP_FILE"), ("aliases_file", "BARK_ALIASES_FILE"),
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
    if not conf.get("mcp_file"):
        conf["mcp_file"] = os.path.join(conf["data_dir"], "mcp.json")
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


MCP_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MCP_LOCK = threading.RLock()
MCP_STATE = None


class McpRpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def _new_mcp_token():
    return "bark_mcp_" + os.urandom(24).hex()


def _default_mcp_state():
    return {"enabled": True, "token": _new_mcp_token()}


def _save_mcp_state(state):
    path = CONF.get("mcp_file") or ""
    if not path:
        return False
    tmp = path + ".tmp"
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def get_mcp_state():
    global MCP_STATE
    with MCP_LOCK:
        if isinstance(MCP_STATE, dict) and MCP_STATE.get("token"):
            return dict(MCP_STATE)
        state = None
        try:
            with open(CONF["mcp_file"], encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict) and isinstance(raw.get("token"), str) and raw["token"]:
                state = {"enabled": bool(raw.get("enabled", True)), "token": raw["token"]}
        except (OSError, ValueError):
            state = None
        if state is None:
            state = _default_mcp_state()
            _save_mcp_state(state)
        MCP_STATE = state
        return dict(state)


def set_mcp_enabled(enabled):
    global MCP_STATE
    with MCP_LOCK:
        state = get_mcp_state()
        state["enabled"] = bool(enabled)
        if not _save_mcp_state(state):
            return None
        MCP_STATE = state
        return dict(state)


def rotate_mcp_token():
    global MCP_STATE
    with MCP_LOCK:
        state = get_mcp_state()
        state["token"] = _new_mcp_token()
        if not _save_mcp_state(state):
            return None
        MCP_STATE = state
        return dict(state)


def _mcp_tool_result(data, is_error=False):
    if not isinstance(data, dict):
        data = {"value": data}
    text = json.dumps(data, ensure_ascii=False, indent=2)
    result = {"content": [{"type": "text", "text": text}], "isError": bool(is_error)}
    if not is_error:
        result["structuredContent"] = data
    return result


def _mcp_tool_error(message):
    return {"content": [{"type": "text", "text": str(message)}], "isError": True}


def _mcp_args(arguments):
    if arguments is None:
        return {}
    if not isinstance(arguments, dict):
        raise McpRpcError(-32602, "arguments 必须是对象")
    return arguments


def _mcp_str(args, key, max_len=4096):
    if key not in args or args[key] is None:
        return ""
    val = args[key]
    if not isinstance(val, str):
        raise McpRpcError(-32602, "参数 " + key + " 必须是字符串")
    if len(val) > max_len:
        raise McpRpcError(-32602, "参数 " + key + " 过长（最多 " + str(max_len) + " 字符）")
    return val


def _mcp_grouped_devices(include_deleted=False):
    devs, err = device_list()
    if err:
        raise RuntimeError(err)
    groups = {}
    order = []
    for d in devs:
        if not include_deleted and not d.get("alive"):
            continue
        t = d.get("token_short") or ""
        g = groups.get(t)
        if g is None:
            g = {
                "name": d.get("name") or "",
                "token_short": t,
                "type": d.get("type") or "",
                "alive": bool(d.get("alive")),
                "updated_at": int(d.get("updated_at") or 0),
                "keys": [],
            }
            groups[t] = g
            order.append(t)
        if d.get("name") and not g["name"]:
            g["name"] = d["name"]
        if d.get("alive"):
            g["alive"] = True
        ua = int(d.get("updated_at") or 0)
        if ua > g["updated_at"]:
            g["updated_at"] = ua
        if d.get("key") and d["key"] not in g["keys"]:
            g["keys"].append(d["key"])
    out = []
    for t in order:
        g = groups[t]
        g["preferred_key"] = g["keys"][0] if g["keys"] else ""
        out.append(g)
    return out


MCP_TOOLS = [
    {
        "name": "get_server_status",
        "title": "获取服务状态",
        "description": "获取 Bark Server 运行状态、版本、设备数量、公网域名与端口配置。",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
        "annotations": {
            "title": "获取服务状态",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "list_devices",
        "title": "列出设备",
        "description": "列出已注册到 Bark Server 的设备及其推送密钥（keys）。send_push 时使用其中任意一个 key 作为 device_key（推荐 preferred_key）。默认不包含回收站里的已删除设备。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_deleted": {
                    "type": "boolean",
                    "description": "是否包含回收站中的已删除设备，默认 false",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "title": "列出设备",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "send_push",
        "title": "发送推送通知",
        "description": "通过 Bark Server 向指定设备发送推送通知。device_key 与 device_keys 至少填一个；body、markdown 或 title 至少填一个。可先调用 list_devices 获取设备 key。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "device_key": {"type": "string", "description": "单个设备的完整推送 key"},
                "device_keys": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "多个设备的完整推送 key，可一次推送给多台设备",
                },
                "title": {"type": "string", "description": "通知标题"},
                "subtitle": {"type": "string", "description": "通知副标题"},
                "body": {"type": "string", "description": "通知正文"},
                "markdown": {"type": "string", "description": "Markdown 格式通知正文（会覆盖 body）"},
                "sound": {"type": "string", "description": "提示音，如 bell、chime、glass、silence"},
                "group": {"type": "string", "description": "通知分组"},
                "icon": {"type": "string", "description": "通知图标 URL"},
                "image": {"type": "string", "description": "通知图片 URL"},
                "level": {"type": "string", "enum": ["active", "timeSensitive", "passive", "critical"], "description": "通知级别"},
                "url": {"type": "string", "description": "点击通知跳转的 URL"},
                "badge": {"type": "number", "description": "应用角标数字"},
                "volume": {"type": "number", "minimum": 0, "maximum": 10, "description": "重要通知音量 0-10，默认 5"},
                "ttl": {"type": "number", "description": "归档消息保留秒数，过期自动删除"},
                "call": {"type": "string", "description": "填 1 时重复播放通知铃声"},
                "copy": {"type": "string", "description": "点击复制时复制到剪贴板的文本"},
                "isArchive": {"type": "string", "description": "填 1 时保存到归档，其他值不保存"},
            },
            "anyOf": [{"required": ["device_key"]}, {"required": ["device_keys"]}],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "发送推送通知",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": False,
            "openWorldHint": False,
        },
    },
    {
        "name": "get_push_logs",
        "title": "获取推送日志",
        "description": "读取 Bark Server 最近推送与设备注册请求日志（时间、状态码、耗时、路由与请求参数）。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                    "description": "返回条数，1-100，默认 20",
                },
            },
            "additionalProperties": False,
        },
        "annotations": {
            "title": "获取推送日志",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
    {
        "name": "rename_device",
        "title": "修改设备备注名",
        "description": "修改设备在管理面板中的备注名（本地别名）。device_key 与 token_short 至少填一个；name 留空可恢复显示原设备名。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "device_key": {"type": "string", "description": "设备的完整推送 key"},
                "token_short": {"type": "string", "description": "设备列表中的 token_short（短标识）"},
                "name": {"type": "string", "description": "新的备注名，留空表示清除备注名"},
            },
            "required": ["name"],
            "anyOf": [{"required": ["device_key"]}, {"required": ["token_short"]}],
            "additionalProperties": False,
        },
        "annotations": {
            "title": "修改设备备注名",
            "readOnlyHint": False,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    },
]


def mcp_call_tool(name, args):
    if name == "get_server_status":
        proc = process_info()
        info = server_info()
        grouped = _mcp_grouped_devices(False)
        db = db_stat()
        data = {
            "status": proc.get("status"),
            "uptime_seconds": proc.get("uptime_seconds", 0),
            "version": CONF.get("app_version") or "",
            "bark_version": info.get("version") or "",
            "devices": len(grouped),
            "public_urls": CONF.get("public_urls") or [],
            "bark_port": CONF.get("bark_port") or "",
            "panel_port": str(CONF.get("port") or ""),
            "ipv6_listen": bool(CONF.get("ipv6")),
            "db_size": db.get("size", 0),
        }
        return _mcp_tool_result(data)

    if name == "list_devices":
        include_deleted = args.get("include_deleted", False)
        if not isinstance(include_deleted, bool):
            raise McpRpcError(-32602, "参数 include_deleted 必须是布尔值")
        devices = _mcp_grouped_devices(include_deleted)
        return _mcp_tool_result({"devices": devices, "count": len(devices)})

    if name == "send_push":
        body = args.get("body")
        markdown = args.get("markdown")
        if body is not None and not isinstance(body, str):
            raise McpRpcError(-32602, "参数 body 必须是字符串")
        if markdown is not None and not isinstance(markdown, str):
            raise McpRpcError(-32602, "参数 markdown 必须是字符串")
        if not (isinstance(body, str) and body.strip()) and not (isinstance(markdown, str) and markdown.strip()) \
                and not (isinstance(args.get("title"), str) and args.get("title").strip()):
            raise McpRpcError(-32602, "body、markdown 或 title 至少填写一个")
        keys = []
        dk = args.get("device_key")
        if dk is not None:
            if not isinstance(dk, str) or not dk.strip():
                raise McpRpcError(-32602, "参数 device_key 必须是非空字符串")
            keys.append(dk.strip())
        dks = args.get("device_keys")
        if dks is not None:
            if not isinstance(dks, list) or not all(isinstance(x, str) and x.strip() for x in dks):
                raise McpRpcError(-32602, "参数 device_keys 必须是非空字符串数组")
            keys.extend(x.strip() for x in dks)
        keys = list(dict.fromkeys(keys))
        if not keys:
            raise McpRpcError(-32602, "需要 device_key 或 device_keys")
        if len(keys) > 50:
            raise McpRpcError(-32602, "一次最多推送给 50 个设备 key")
        base = {}
        if isinstance(body, str) and body != "":
            base["body"] = body
        for field, max_len in (("title", 256), ("subtitle", 256), ("sound", 64),
                               ("group", 128), ("icon", 2048), ("image", 2048),
                               ("markdown", 8192), ("level", 64), ("url", 2048),
                               ("call", 16), ("copy", 2048), ("isArchive", 16)):
            val = _mcp_str(args, field, max_len)
            if val != "":
                base[field] = val
        if base.get("level") and base["level"] not in ("active", "timeSensitive", "passive", "critical"):
            raise McpRpcError(-32602, "参数 level 必须是 active、timeSensitive、passive 或 critical")
        for field, lo, hi in (("badge", None, None), ("volume", 0, 10), ("ttl", 0, None)):
            if field not in args or args[field] is None:
                continue
            val = args[field]
            if isinstance(val, bool) or not isinstance(val, (int, float)):
                raise McpRpcError(-32602, "参数 " + field + " 必须是数字")
            if lo is not None and val < lo or hi is not None and val > hi:
                raise McpRpcError(-32602, "参数 " + field + " 超出范围")
            base[field] = val
        results = []
        ok_count = 0
        for k in keys:
            payload = dict(base)
            payload["device_key"] = k
            result = do_push(payload)
            if str(result.get("code")) == "200":
                ok_count += 1
            results.append({"device_key": k, "result": result})
        data = {"results": results, "success": ok_count, "failed": len(results) - ok_count}
        return _mcp_tool_result(data, is_error=(ok_count == 0))

    if name == "get_push_logs":
        limit = args.get("limit", 20)
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise McpRpcError(-32602, "参数 limit 必须是整数")
        if limit < 1 or limit > 100:
            raise McpRpcError(-32602, "参数 limit 超出范围（1-100）")
        logs = parse_logs(limit)
        return _mcp_tool_result({"logs": logs, "count": len(logs)})

    if name == "rename_device":
        if "name" not in args or not isinstance(args.get("name"), str):
            raise McpRpcError(-32602, "参数 name 必须是字符串")
        new_name = args["name"].strip()
        if len(new_name) > 60:
            raise McpRpcError(-32602, "参数 name 过长（最多 60 字符）")
        dk = _mcp_str(args, "device_key", 512).strip()
        ts = _mcp_str(args, "token_short", 128).strip()
        if not dk and not ts:
            raise McpRpcError(-32602, "需要 device_key 或 token_short")
        devs, err = device_list()
        if err:
            return _mcp_tool_error("读取设备失败：" + err)
        match_token = None
        if dk:
            for d in devs:
                if d.get("key") == dk:
                    if d.get("alive"):
                        match_token = d.get("token_short")
                    break
        elif ts:
            for d in devs:
                short = d.get("token_short") or ""
                if d.get("alive") and (short == ts or short.rstrip("…") == ts.rstrip("…")):
                    match_token = short
                    break
        if not match_token:
            return _mcp_tool_error("找不到匹配的设备，请先调用 list_devices 查看")
        aliases = load_aliases()
        if new_name:
            aliases[match_token] = new_name
        else:
            aliases.pop(match_token, None)
        if not save_aliases(aliases):
            return _mcp_tool_error("保存失败")
        return _mcp_tool_result({"ok": True, "token_short": match_token, "name": new_name})

    raise McpRpcError(-32602, "未知工具：" + str(name))


def mcp_dispatch(method, params):
    if not isinstance(params, dict):
        params = {}
    if method == "initialize":
        ver = params.get("protocolVersion")
        proto = ver if isinstance(ver, str) and ver in MCP_PROTOCOLS else MCP_PROTOCOLS[0]
        return {
            "protocolVersion": proto,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {
                "name": "bark-server",
                "title": "Bark Server",
                "version": CONF.get("app_version") or "1.0.3",
            },
            "instructions": "Bark Server 本地推送服务。先用 list_devices 查看设备与完整 key，再用 send_push 发送通知；get_push_logs 查看最近推送/注册日志，rename_device 修改设备备注名，get_server_status 查看服务状态。",
        }
    if method in ("ping", "notifications/initialized"):
        return {}
    if method == "tools/list":
        return {"tools": MCP_TOOLS}
    if method == "resources/list":
        return {"resources": []}
    if method == "prompts/list":
        return {"prompts": []}
    if method == "tools/call":
        name = params.get("name")
        if not isinstance(name, str) or not name:
            raise McpRpcError(-32602, "缺少工具名称")
        args = _mcp_args(params.get("arguments"))
        try:
            return mcp_call_tool(name, args)
        except McpRpcError:
            raise
        except Exception as e:
            return _mcp_tool_error("执行失败：" + str(e))
    raise McpRpcError(-32601, "不支持的 MCP 方法：" + str(method))


def mcp_jsonrpc_response(msg):
    if not isinstance(msg, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    if msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32600, "message": "Invalid Request"}}
    if "id" not in msg:
        return None
    req_id = msg.get("id")
    try:
        result = mcp_dispatch(msg["method"], msg.get("params"))
        return {"jsonrpc": "2.0", "id": req_id, "result": result}
    except McpRpcError as e:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": e.code, "message": e.message}}
    except Exception as e:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": "Internal error: " + str(e)}}


class Handler(BaseHTTPRequestHandler):
    server_version = "bark-panel/1.2-native"
    protocol_version = "HTTP/1.1"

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

    def _mcp_auth(self, u):
        state = get_mcp_state()
        if not state.get("enabled", True):
            return "disabled", state
        token = state.get("token") or ""
        cand = ""
        auth = self.headers.get("Authorization") or ""
        if auth[:7].lower() == "bearer ":
            cand = auth[7:].strip()
        if not cand:
            cand = (parse_qs(u.query).get("token") or [""])[0]
        if not cand:
            cand = (self.headers.get("X-MCP-Token") or "").strip()
        if token and cand and hmac.compare_digest(cand, token):
            return "ok", state
        return "unauthorized", state

    def _mcp_deny(self, status):
        if status == "disabled":
            return self._send(403, {"error": "mcp_disabled", "message": "MCP 服务未启用"},
                              headers={"Connection": "close"})
        return self._send(401, {"error": "unauthorized", "message": "缺少或无效的 MCP 访问令牌"},
                          headers={"WWW-Authenticate": "Bearer realm=\"bark-mcp\"",
                                   "Connection": "close"})

    def _mcp_post(self, u):
        status, _ = self._mcp_auth(u)
        if status != "ok":
            return self._mcp_deny(status)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            n = 0
        if n < 0 or n > 1048576:
            return self._send(413, {"jsonrpc": "2.0", "id": None,
                                    "error": {"code": -32600, "message": "Request too large"}},
                              headers={"Connection": "close"})
        raw = self.rfile.read(n) if n else b""
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else None
        except Exception:
            return self._send(400, {"jsonrpc": "2.0", "id": None,
                                    "error": {"code": -32700, "message": "Parse error"}})
        if isinstance(payload, list):
            if not payload:
                return self._send(400, {"jsonrpc": "2.0", "id": None,
                                        "error": {"code": -32600, "message": "Invalid Request"}})
            responses = []
            for item in payload:
                resp = mcp_jsonrpc_response(item)
                if resp is not None:
                    responses.append(resp)
            if not responses:
                return self._send(202, "")
            return self._send(200, responses)
        if not isinstance(payload, dict):
            return self._send(400, {"jsonrpc": "2.0", "id": None,
                                    "error": {"code": -32600, "message": "Invalid Request"}})
        resp = mcp_jsonrpc_response(payload)
        if resp is None:
            return self._send(202, "")
        return self._send(200, resp)

    def do_DELETE(self):
        path = self._path()
        u = urlparse(self.path)
        u = u._replace(path=path)
        if path in ("/mcp", "/mcp/"):
            status, _ = self._mcp_auth(u)
            if status != "ok":
                return self._mcp_deny(status)
            return self._send(200, {"ok": True})
        return self._send(404, {"error": "not found"})

    def do_OPTIONS(self):
        path = self._path()
        if path in ("/mcp", "/mcp/"):
            return self._send(204, "", headers={"Allow": "POST, GET, DELETE, OPTIONS"})
        return self._send(404, {"error": "not found"})

    def do_GET(self):
        u = urlparse(self.path)
        u = u._replace(path=self._path())
        q = parse_qs(u.query)
        if u.path in ("/mcp", "/mcp/"):
            status, _ = self._mcp_auth(u)
            if status != "ok":
                return self._mcp_deny(status)
            return self._send(405, {"error": "method_not_allowed",
                                    "message": "MCP 端点仅支持 POST（Streamable HTTP）"},
                              headers={"Allow": "POST"})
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
            if u.path == "/api/mcp":
                st = get_mcp_state()
                prefix = (CONF.get("prefix") or "").rstrip("/")
                urls = CONF.get("public_urls") or []
                lan_base = "http://" + (lan_ip() or "127.0.0.1") + ":" + \
                    (CONF.get("bark_port") or "28080") + "/mcp"
                public_bases = [u.rstrip("/") + "/mcp" for u in urls if u]
                native_base = public_bases[0] if public_bases else lan_base
                return self._send(200, {
                    "enabled": bool(st.get("enabled")),
                    "token": st.get("token") or "",
                    "path": prefix + "/mcp",
                    "native_mcp_base": native_base,
                    "native_mcp_lan": lan_base,
                    "native_mcp_publics": public_bases,
                    "tools": [t["name"] for t in MCP_TOOLS],
                    "version": CONF.get("app_version") or "",
                })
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
        path = self._path()
        u = urlparse(self.path)
        u = u._replace(path=path)
        if path in ("/mcp", "/mcp/"):
            return self._mcp_post(u)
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
            if u.path == "/api/mcp/config":
                if not isinstance(body.get("enabled"), bool):
                    return self._send(400, {"error": "enabled 必须是布尔值"})
                st = set_mcp_enabled(body["enabled"])
                if st is None:
                    return self._send(500, {"error": "保存失败"})
                return self._send(200, {"ok": True, "enabled": st["enabled"]})
            if u.path == "/api/mcp/token":
                st = rotate_mcp_token()
                if st is None:
                    return self._send(500, {"error": "保存失败"})
                return self._send(200, {"ok": True, "token": st["token"]})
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
    sock = CONF.get("socket") or ""
    mcp_state = get_mcp_state()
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
          f"(db={CONF['db_path']}, auth={'on' if CONF.get('password') else 'off'}, "
          f"mcp={'on' if mcp_state.get('enabled') else 'off'})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
