# Mening AI: veb, kompyuter va telefon ilovasi

Hammasi bitta `index.html` fayliga asoslangan. Uchta yo'li bor:

## 1) Veb + PWA (eng oson, telefon va kompyuter uchun)

1. Shu papkani **Netlify Drop** (app.netlify.com/drop), **GitHub Pages** yoki **Vercel**'ga yuklang. Sayt `https://` bo'lishi shart.
2. **Telefon:** Chrome'da saytni oching, menyudan "Ilovani o'rnatish" / "Bosh ekranga qo'shish" (iPhone'da Safari: Ulashish, keyin "Bosh ekranga qo'shish").
3. **Kompyuter:** Chrome/Edge manzil qatoridagi "O'rnatish" tugmasi.

O'rnatilgach ilova alohida oynada ochiladi va oflayn qobig'i keshlanadi.

## 2) Desktop ilova (Windows / macOS / Linux)

Kompyuterda Node.js 20 kerak:

    cd desktop
    npm install
    npm start        # sinab ko'rish
    npm run dist     # o'rnatuvchi fayl: desktop/dist/

Hamma OS uchun avtomatik yig'ish: papkani GitHub'ga yuklang, Actions bo'limida **"Desktop ilovani yig'ish"** ni ishga tushiring. Tayyor `.exe`, `.dmg`, `.AppImage` fayllar Artifacts'da chiqadi.

Desktop ilovada provayder, MCP va konnektor so'rovlari brauzerdagi CORS to'siqlarisiz ishlaydi.
Imzolanmagan ilovalarda Windows (SmartScreen) va macOS (Gatekeeper) ogohlantirish chiqaradi, bu normal.

## 3) Android ilova (APK)

Eng oson: PWA'ni o'rnating (1-band). APK kerak bo'lsa (Node.js 20 va Android Studio kerak):

    cd mobile
    npm install
    npm run android     # Android Studio ochiladi, u yerdan Build > Build APK

iPhone uchun App Store'ga chiqarish Apple Developer akkaunti va Mac talab qiladi. Odatda PWA yetarli.

## Supabase

`supabase-setup.sql` ni Supabase SQL Editor'da bir marta ishga tushiring (chatlar, sozlamalar, bilimlar bazasi, ulashish va fayl omborini yaratadi).
Fayl yangilangan bo'lsa, qayta ishga tushirish xavfsiz.

## Bepul modellar (muhim)

- **Pollinations:** kalitsiz (anonim) kirish olib tashlangan yoki beqaror. Bepul kalit oling: enter.pollinations.ai (karta kerak emas), keyin 🤖 menyusiga `sk_...` kalitni qo'ying. Sayt uni o'zi taniydi va modellarini topadi.
- **Puter:** birinchi marta 🤖 menyusidagi **🔑 Puter akkauntiga kirish** tugmasini bosing (yoki chiqqan oynada Continue). Kirgach modellar ro'yxati o'zi yangilanadi.
- **Gemini:** aistudio.google.com dan bepul kalit (Gemini Pro obunasi API kaliti bermaydi).

## Yangi imkoniyatlar bo'yicha eslatmalar

- **📞 Qo'ng'iroq rejimi:** Chrome (Android/kompyuter) kerak. Ovoz tanish va brauzer ovozi ishlatiladi; o'zbek tili ovozi qurilmangizda bo'lmasa, standart ovoz o'qiydi. Ovoz tili: Sozlamalar.
- **Rejalashtirilgan vazifalar:** ilova ochiq bo'lganda yoki ochilganda (vaqt o'tgan bo'lsa) ishlaydi. Ilova butunlay yopiq bo'lsa ham ishlashi uchun vazifada "Faqat serverda" ni belgilang va quyidagini bajaring:
  1. `supabase-setup.sql` ni ishga tushiring (oxiridagi cron qismini sharhdan chiqarib, `LOYIHA_ID` va `SERVICE_ROLE_KEY` ni almashtiring).
  2. `supabase functions deploy run-tasks` (Supabase CLI bilan).
  Funksiya service-role bilan ishlaydi va saqlangan agent kalitlaringizni o'qiydi, shuning uchun faqat shaxsiy loyihangizga joylang.
- **Jamoaviy hujjatlar:** Supabase'da Realtime yoqilgan bo'lishi kerak (odatda yoqilgan). Havola olgan har kim akkauntsiz tahrirlay oladi; havolani faqat ishongan odamlarga bering. Matn oddiy (formatsiz).
- **Sarf hisoblagich:** token soni taxminiy. Narxlarni provayderingiz saytidan ko'rib o'zingiz kiriting.

## Xavfsizlik

- Agent kalitlari Supabase'dagi sizning qatoringizda saqlanadi (RLS bilan himoyalangan).
- AI yaratgan ilovalar va ishga tushirilgan kodlar yopiq (sandbox) oynada ishlaydi, kalitlaringizga kira olmaydi.
