# النشر

## 1) الصفحة على Cloudflare Pages

المشروع اسمه `qawafil-demo`، ولينكه https://qawafil-demo.pages.dev/. اللي بيتنشر
هو مجلد `dist/` (صفحة + `convoys.json`).

```bash
python3 site/build.py     # بيطلع dist/index.html + dist/convoys.json

export CLOUDFLARE_API_TOKEN=...        # توكن Pages:Edit
export CLOUDFLARE_ACCOUNT_ID=...       # من `npx wrangler whoami`
npx --yes wrangler@3 pages deploy dist --project-name qawafil-demo --branch main
```

أو مرة واحدة على الجهاز: `npx wrangler login` وبعدها نفس أمر النشر من غير توكن.

الصفحة قالب واحد بيقرا `convoys.json` من نفس المجلد عند الفتح. عشان كده أي تحديث
بيانات محتاج نشر جديد للمجلد، ومحتاج الاتنين (`index.html` و `convoys.json`) يترفعوا مع بعض.

## 2) التشغيل اليومي على GitHub Actions

الملف: `.github/workflows/daily.yml`. بيشتغل ٦ الصبح بتوقيت القاهرة (فيه موعدين
UTC والخطوة الأولى بتتأكد إن ساعة القاهرة ٦ فعلًا، عشان التوقيت الصيفي).

محتاج سرّين في الريبو (Settings → Secrets and variables → Actions → New repository secret):

| الاسم | إيه هو |
| --- | --- |
| `CLOUDFLARE_API_TOKEN` | توكن Cloudflare بصلاحية Pages:Edit على الحساب |
| `CLOUDFLARE_ACCOUNT_ID` | معرّف الحساب، بيظهر في `npx wrangler whoami` |

من غير السرّين، الخطوة الأخيرة (النشر) هتفشل، لكن تحديث البيانات والكوميت هيكملوا.

التشغيل بالإيد من تبويب Actions → «تحديث القوافل اليومي» → Run workflow.

## 3) البوت على Cloudflare Workers (اختياري)

```bash
cd bot
npx wrangler secret put WHATSAPP_TOKEN      # توكن Meta
npx wrangler secret put PHONE_NUMBER_ID     # رقم واتساب الأعمال
npx wrangler secret put VERIFY_TOKEN        # أي كلمة سر تختارها
npx wrangler secret put WHATSAPP_APP_SECRET # App Secret من لوحة تطبيق Meta
npx wrangler deploy
```

بعدها في Meta for Developers:

1. أنشئ تطبيق WhatsApp Business وأضف رقم.
2. Callback URL: `https://qawafil-bot.<account>.workers.dev/webhook`
3. Verify token: نفس `VERIFY_TOKEN`.

**مهم:** الـ webhook بيتحقق من توقيع `X-Hub-Signature-256` بـ`WHATSAPP_APP_SECRET`.
لو السر مش متظبط في الـ Worker، كل رسالة جاية بترجع 403 ومفيش رد — ده مقصود،
عشان محدش يقدر يبعت للـ webhook رسائل مزيّفة.
4. اشترك في حقل `messages`.

## 4) ملاحظات

- `scraper/gnews.py` بيحوّل لينك جوجل نيوز للينك الناشر عن طريق توكن الصفحة
  (`data-n-a-sg` + `data-n-a-ts`). لو جوجل غيّر الصفحة، اللينك بيرجع `None` والخبر
  بيتخطى — مفيش لينك مخمّن.
- بعض الناشرين بيرفضوا الطلبات (403) زي الدستور وبوابة الأهرام؛ الخبر بيتخطى وبيتسجل
  في اللوج، والتشغيل بيكمل.
- الأخبار اللي بتتكلم عن نتائج قوافل انتهت بتتجاهل تلقائيًا (بوابة الجودة بترفض أي
  قافلة تاريخها فات).
- أي خبر بيذكر تاريخ بدون أرقام صريحة بيتسجل «غير مؤكد»، ومش بيتحول لتاريخ.
