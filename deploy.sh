#!/usr/bin/env bash
# نشر «قوافل» بأمر واحد.
#   ./deploy.sh            تحديث البيانات + بناء الصفحة + النشر (صفحة + بوت)
#   ./deploy.sh check      فحص المتطلبات فقط بدون نشر
#   ./deploy.sh site       الصفحة فقط
#   ./deploy.sh bot        البوت فقط
#   SKIP_FETCH=1 ./deploy.sh   نشر بدون سحب أخبار جديدة
set -euo pipefail
cd "$(dirname "$0")"
MODE="${1:-all}"
PROJECT="${PAGES_PROJECT:-qawafil}"
WORKER="${WORKER_NAME:-qawafil-bot}"

say() { printf '\n== %s\n' "$1"; }
WR="npx --yes wrangler@3"
auth_state() {
  local out
  if [ -n "${CLOUDFLARE_API_TOKEN:-}" ]; then echo connected; return; fi
  if out=$($WR whoami 2>&1) && ! printf '%s' "$out" | grep -qi 'not authenticated'; then
    echo connected
  else
    echo none
  fi
}
fail() { printf '\n✗ %s\n' "$1" >&2; exit 1; }

for bin in python3 node npx; do
  command -v "$bin" >/dev/null 2>&1 || fail "محتاج $bin يكون متثبت"
done

if [ "$MODE" = "check" ]; then
  say "فحص المتطلبات"
  python3 -c 'import sys; assert sys.version_info >= (3, 8)' && echo "python3: ok"
  node -e 'console.log("node: " + process.version)'
  echo "wrangler: $($WR --version 2>/dev/null | tail -1 || echo 'مش متاح')"
  if [ "$(auth_state)" = "connected" ]; then
    echo "حساب كلاودفلير: متصل"
    $WR whoami 2>/dev/null | sed -n '/associated with/,$p' | head -5
  else
    echo "حساب كلاودفلير: مش متصل — شغّل: npx wrangler login"
  fi
  echo "البيانات: $(python3 -c "import json;d=json.load(open('data/convoys.json'));print(d['count'],'قافلة')" 2>/dev/null || echo 'مفيش')"
  exit 0
fi

if [ "$MODE" != "bot" ] && [ "${SKIP_FETCH:-0}" != "1" ]; then
  say "تحديث أخبار المحافظات"
  python3 -m scraper.fetch --governorates الإسماعيلية البحيرة الشرقية الدقهلية --days 45 \
    || echo "تعذر سحب أخبار جديدة — هنشر بالبيانات الموجودة"
  python3 -m scraper.pipeline
  python3 -m scraper.eval || echo "تحذير: الدقة أقل من الحد"
fi

if [ "$MODE" != "bot" ]; then
  say "بناء الصفحة"
  (cd site && python3 build.py)

  say "فحص حساب كلاودفلير"
  [ "$(auth_state)" = "connected" ] || fail "مش متصل بكلاودفلير. شغّل: npx wrangler login"

  say "نشر الصفحة"
  $WR pages project create "$PROJECT" --production-branch main >/dev/null 2>&1 || true
  $WR pages deploy dist --project-name "$PROJECT" --branch main --commit-dirty=true
fi

if [ "$MODE" != "site" ]; then
  say "نشر البوت"
  ( cd bot && node build_data.mjs && $WR deploy --name "$WORKER" )
fi

say "تم"
echo "الريبو:   https://github.com/${GITHUB_OWNER:-mohamedshokr1}/${GITHUB_REPO:-qawafil}"
echo "الصفحة:  https://${PROJECT}.pages.dev"
echo "البوت:    https://${WORKER}.<account>.workers.dev"
echo "لو البوت لسه بيرد بخطأ، تأكد إن الأسرار متسجلة:"
echo "  cd bot && npx wrangler secret put WHATSAPP_TOKEN"
echo "  cd bot && npx wrangler secret put PHONE_NUMBER_ID"
echo "  cd bot && npx wrangler secret put VERIFY_TOKEN"
