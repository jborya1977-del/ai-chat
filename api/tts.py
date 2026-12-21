from http.server import BaseHTTPRequestHandler
import asyncio
import json
import re
import urllib.parse
import urllib.request
import edge_tts

SUPABASE_URL = "https://murfghwkjfjdohlrxmwy.supabase.co"
SUPABASE_ANON = "sb_publishable_e8rLQxkHGlT-7ZSr2COG7A_XgANSdtY"

ALLOWED_ORIGINS = {
    "https://baxtiai.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
}

ALLOWED_VOICES = {
    "uz-UZ-SardorNeural",
    "uz-UZ-MadinaNeural",
    "ru-RU-DmitryNeural",
    "ru-RU-SvetlanaNeural",
    "en-US-AndrewNeural",
    "en-US-AriaNeural",
}

RATE_RE = re.compile(r"^[+-]\d{1,2}%$")


def verify_supabase_token(token: str) -> bool:
    token = (token or "").strip()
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


async def synthesize(text: str, voice: str, rate: str = "+0%") -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def _json_err(self, code: int, msg: str):
        body = json.dumps({"error": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _extract_token(self, qs=None) -> str:
        ah = self.headers.get("Authorization", "")
        if ah.startswith("Bearer "):
            return ah[7:].strip()
        if qs and "token" in qs:
            return (qs.get("token") or [""])[0]
        return ""

    def _handle(self, text: str, voice: str, rate: str, token: str):
        origin = self.headers.get("Origin", "")
        if origin and origin not in ALLOWED_ORIGINS:
            return self._json_err(403, "Ruxsat etilmagan domen")
        if not verify_supabase_token(token):
            return self._json_err(401, "Kirish talab qilinadi")
        text = (text or "").strip()
        if not text:
            return self._json_err(400, "Matn bo'sh")
        text = text[:3000]
        if voice not in ALLOWED_VOICES:
            voice = "uz-UZ-SardorNeural"
        if not isinstance(rate, str) or not RATE_RE.match(rate):
            rate = "+0%"
        try:
            audio = asyncio.run(synthesize(text, voice, rate))
            if not audio:
                return self._json_err(502, "Ovoz yaratilmadi")
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)
        except Exception as e:
            self._json_err(500, f"TTS xatosi: {e}")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        text = (qs.get("text") or [""])[0]
        voice = (qs.get("voice") or ["uz-UZ-SardorNeural"])[0]
        rate = (qs.get("rate") or ["+0%"])[0]
        self._handle(text, voice, rate, self._extract_token(qs))

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 65536:
                return self._json_err(413, "Matn juda uzun")
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return self._json_err(400, "Noto'g'ri JSON")
        self._handle(
            data.get("text", ""),
            data.get("voice", "uz-UZ-SardorNeural"),
            data.get("rate", "+0%"),
            self._extract_token(),
        )
