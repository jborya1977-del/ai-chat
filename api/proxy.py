from http.server import BaseHTTPRequestHandler
import json
import urllib.request
import urllib.error
import urllib.parse
import ipaddress
import socket

SUPABASE_URL = "https://murfghwkjfjdohlrxmwy.supabase.co"
SUPABASE_ANON = "sb_publishable_e8rLQxkHGlT-7ZSr2COG7A_XgANSdtY"
MAX_BODY_BYTES = 4_000_000

ALLOWED_ORIGINS = {
    "https://baxtiai.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
}

ALLOWED_HOSTS = {
    "generativelanguage.googleapis.com",
    "api.openai.com",
    "api.anthropic.com",
    "openrouter.ai",
    "api.groq.com",
    "api.x.ai",
    "api.deepseek.com",
    "api.mistral.ai",
    "api.openoxai.com",
    "openoxai.com",
    "api.tavily.com",
    "r.jina.ai",
}


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, 403, "Redirect ruxsat etilmagan", headers, None)


_opener = urllib.request.build_opener(NoRedirectHandler())


def verify_supabase_token(auth_header: str) -> bool:
    if not auth_header or not auth_header.startswith("Bearer "):
        return False
    token = auth_header[7:].strip()
    if len(token) < 20:
        return False
    req = urllib.request.Request(
        SUPABASE_URL + "/auth/v1/user",
        headers={"apikey": SUPABASE_ANON, "Authorization": "Bearer " + token},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8") or "{}")
            return bool(data.get("id"))
    except Exception:
        return False


def is_allowed_host(host: str) -> bool:
    h = host.lower().rstrip(".")
    return h in ALLOWED_HOSTS or h.endswith(".openoxai.com")


def is_global_ip(addr: str) -> bool:
    ip = ipaddress.ip_address(addr)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global


def is_safe_url(url: str) -> bool:
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme != "https" or not p.hostname:
            return False
        if p.port not in (None, 443):
            return False
        if not is_allowed_host(p.hostname):
            return False
        infos = socket.getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM)
        if not infos:
            return False
        for info in infos:
            if not is_global_ip(info[4][0]):
                return False
        return True
    except Exception:
        return False


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _json_err(self, code: int, msg: str):
        body = json.dumps({"error": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        origin = self.headers.get("Origin", "")
        if origin and origin not in ALLOWED_ORIGINS:
            return self._json_err(403, "Ruxsat etilmagan domen")

        if not verify_supabase_token(self.headers.get("Authorization", "")):
            return self._json_err(401, "Kirish talab qilinadi")

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self._json_err(400, "Noto'g'ri Content-Length")

        if length > MAX_BODY_BYTES:
            return self._json_err(413, "So'rov hajmi 4 MB dan oshmasligi kerak")

        try:
            raw = self.rfile.read(length)
            req_data = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return self._json_err(400, "Noto'g'ri JSON")

        url = str(req_data.get("url") or "").strip()
        method = str(req_data.get("method") or "GET").upper()
        if method not in ("GET", "POST"):
            return self._json_err(405, "Faqat GET/POST ruxsat etilgan")
        if not is_safe_url(url):
            return self._json_err(403, "Ruxsat etilmagan manzil yoki host")

        headers = {}
        raw_h = req_data.get("headers") or {}
        if isinstance(raw_h, dict):
            for k, v in raw_h.items():
                kl = str(k).lower()
                if kl in ("host", "content-length", "connection", "origin", "referer", "cookie"):
                    continue
                headers[str(k)] = str(v)
        headers.setdefault("User-Agent", "BaxtiAI-Proxy/2.0")

        body_bytes = None
        if method == "POST" and "body" in req_data and req_data["body"] is not None:
            b = req_data["body"]
            body_bytes = b.encode("utf-8") if isinstance(b, str) else json.dumps(b).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

        req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
        try:
            with _opener.open(req, timeout=55) as resp:
                ct = resp.headers.get("Content-Type") or "application/json; charset=utf-8"
                self.send_response(resp.status)
                self._cors()
                self.send_header("Content-Type", ct)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            err_body = (e.read() if e.fp else str(e.reason).encode("utf-8"))[:16384]
            ct = (e.headers.get("Content-Type") if e.headers else None) or "text/plain; charset=utf-8"
            self.send_response(e.code)
            self._cors()
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
        except Exception as e:
            self._json_err(502, f"Proxy xatosi: {e}")
