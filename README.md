# Baxti AI — Shaxsiy ko'p modelli AI Studio

Vercel, Supabase va o'zbekcha Neural TTS (Sardor / Madina) bilan ishlaydigan shaxsiy AI veb-ilovasi.

## Loyiha tuzilishi

- `index.html` — asosiy veb-ilova (PWA, yorug'/qorong'i mavzu, model katalogi, ovozli suhbat, fayl/ofis generatori).
- `sw.js` va `manifest.webmanifest` — PWA va oflayn kesh (`/api/*` keshlanmaydi).
- `api/tts.py` — Vercel Python funksiyasi (`edge-tts` orqali o'zbekcha Sardor/Madina ovozi; Supabase JWT bilan himoyalangan).
- `api/proxy.py` — CORS'siz xavfsiz proksi (faqat ruxsat etilgan AI provayderlar, SSRF va redirect himoyasi, Supabase JWT tekshiruvi).
- `vercel.json` — server funksiyalari uchun vaqt chegarasi (`maxDuration: 60`).
- `requirements.txt` — Python kutubxonalari (`edge-tts`).
- `supabase-setup.sql` — Supabase jadvallari, RLS siyosatlari va cheklovlar.

## Vercel'ga joylash

1. Barcha fayllarni GitHub repozitoriyingizning ildiz papkasiga yuklang (`index.html`, `sw.js`, `manifest.webmanifest`, `icon.svg`, `vercel.json`, `requirements.txt`, `api/tts.py`, `api/proxy.py`).
2. Vercel'da repozitoriyni ulang — Python funksiyalari (`/api/tts`, `/api/proxy`) avtomatik ishga tushadi.
3. Supabase Dashboard → **Authentication → Sign In / Providers** bo'limida shaxsiy foydalanish uchun **Allow new users to sign up** bandini o'chirib qo'ying.
4. Saytga kirib, **🤖 Agentlar** menyusidan o'zingizning AI API kalitingizni (Gemini, OpenOxAI, OpenRouter, Groq va h.k.) qo'shing.
