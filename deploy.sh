#!/usr/bin/env bash
# نشر قوافل: الصفحة على Cloudflare Pages، والبوت على Cloudflare Workers.
# قبل التشغيل: wrangler login  (وبعدها تحط أسرار واتساب مرة واحدة)
set -e
cd "$(dirname "$0")"

echo "== تحديث البيانات"
python3 -m scraper.fetch --governorates الإسماعيلية البحيرة الشرقية الدقهلية --days 45
python3 -m scraper.pipeline
python3 -m scraper.eval

echo "== بناء الصفحة"
(cd site && python3 build.py)

echo "== نشر الصفحة"
npx wrangler pages deploy site --project-name qawafil --commit-dirty=true

echo "== بناء بيانات البوت ونشره"
(cd bot && node build_data.mjs && npx wrangler deploy)

echo "تم."
