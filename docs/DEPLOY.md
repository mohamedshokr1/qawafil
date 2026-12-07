# النشر

## 1) الصفحة على Cloudflare Pages

```bash
npm i -g wrangler
wrangler login
wrangler pages project create qawafil --production-branch main
wrangler pages deploy site --project-name qawafil
```

النتيجة: `https://qawafil.pages.dev`.

ملاحظة: `workers.dev` خاص بالـ Workers، والـ Pages بيطلع على `pages.dev`. لو مطلوب
الموقع على `workers.dev` تحديدًا، انشره Worker بملف ثابت (assets) بدل Pages:

```bash
wrangler deploy --config wrangler.site.toml
```

(الإعداد جاهز في `wrangler.site.toml` + `deploy/static-worker.js`، والنتيجة
`https://qawafil.<account>.workers.dev`.)

## 2) البوت على Cloudflare Workers

```bash
cd bot
npx wrangler secret put WHATSAPP_TOKEN      # توكن Meta
npx wrangler secret put PHONE_NUMBER_ID     # رقم واتساب الأعمال
npx wrangler secret put VERIFY_TOKEN        # أي كلمة سر تختارها
npx wrangler deploy
```

النتيجة: `https://qawafil-bot.<account>.workers.dev`.

بعدها في Meta for Developers:

1. أنشئ تطبيق WhatsApp Business وأضف رقم.
2. Callback URL: `https://qawafil-bot.<account>.workers.dev/webhook`
3. Verify token: نفس `VERIFY_TOKEN`.
4. اشترك في حقل `messages`.

الاختبار: ابعت «البحيرة» على الرقم، المفروض يرد بأقرب 3 قوافل مع المصادر.

## 3) تحديث البيانات

```bash
python3 -m scraper.fetch --governorates الإسماعيلية البحيرة الشرقية الدقهلية --days 45
python3 -m scraper.pipeline
cd site && python3 build.py && wrangler pages deploy . --project-name qawafil
cd ../bot && node build_data.mjs && npx wrangler deploy
```

## 4) ملاحظات

- `scraper/fetch.py` بيقرأ RSS أخبار جوجل لكل محافظة. بعض روابط جوجل بتحتاج فتح
  لإظهار لينك الناشر الأصلي؛ لو حصل كده، استخدم `--urls` بلينكات الناشر مباشرة.
- الأخبار اللي بتتكلم عن نتائج قوافل انتهت بتتجاهل تلقائيًا (مفيش تواريخ قادمة).
- أي خبر بيذكر تاريخ بدون أرقام صريحة بيتسجل «غير مؤكد»، ومش بيتحول لتاريخ.
