from http.server import BaseHTTPRequestHandler
import asyncio
import json
import urllib.parse
import edge_tts

ALLOWED_VOICES = {
    "uz-UZ-SardorNeural",
    "uz-UZ-MadinaNeural",
    "ru-RU-DmitryNeural",
    "ru-RU-SvetlanaNeural",
    "en-US-AndrewNeural",
    "en-US-AriaNeural",
}


async def synthesize(text: str, voice: str, rate: str = "+0%") -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    audio = bytearray()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json_err(self, code: int, msg: str):
        body = json.dumps({"error": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle(self, text: str, voice: str, rate: str):
        text = (text or "").strip()
        if not text:
            return self._json_err(400, "Matn bo'sh")
        text = text[:3000]
        if voice not in ALLOWED_VOICES:
            voice = "uz-UZ-SardorNeural"
        if not rate or not isinstance(rate, str):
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
        self._handle(text, voice, rate)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(length, 65536))
            data = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return self._json_err(400, "Noto'g'ri JSON")
        self._handle(
            data.get("text", ""),
            data.get("voice", "uz-UZ-SardorNeural"),
            data.get("rate", "+0%"),
        )
