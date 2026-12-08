#!/usr/bin/env bash
# رفع الريبو على جيت هاب (بيقرأ GITHUB_TOKEN أو GH_TOKEN من البيئة، ومش بيطبعه).
#   ./github-push.sh            أنشئ الريبو لو مش موجود وارفع كل الكوميتات
#   ./github-push.sh check      اتأكد من التوكن والحساب بس
set -euo pipefail
cd "$(dirname "$0")"

TOKEN="${GITHUB_TOKEN:-${GH_TOKEN:-}}"
[ -n "$TOKEN" ] || { echo "✗ مفيش GITHUB_TOKEN أو GH_TOKEN في البيئة" >&2; exit 1; }

OWNER="${GITHUB_OWNER:-mohamedshokr1}"
REPO="${GITHUB_REPO:-qawafil}"
API="https://api.github.com"

auth() { curl -sS -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" "$@"; }

LOGIN=$(auth "$API/user" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("login",""))')
[ -n "$LOGIN" ] || { echo "✗ التوكن مش صالح" >&2; exit 1; }
echo "الحساب: $LOGIN"

if [ "${1:-push}" = "check" ]; then
  if auth -o /dev/null -w '%{http_code}' "$API/repos/$OWNER/$REPO" | grep -q '^200$'; then
    echo "الريبو موجود: $OWNER/$REPO"
  else
    echo "الريبو لسه مش موجود — هيتعمل عند التشغيل"
  fi
  exit 0
fi

if ! auth -o /dev/null -w '%{http_code}' "$API/repos/$OWNER/$REPO" | grep -q '^200$'; then
  echo "إنشاء $OWNER/$REPO"
  auth -X POST "$API/user/repos" \
    -d "{\"name\":\"$REPO\",\"description\":\"تقويم القوافل الطبية المجانية في مصر\",\"private\":false,\"has_issues\":false,\"has_wiki\":false}" \
    >/dev/null
fi

if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "https://x-access-token:${TOKEN}@github.com/$OWNER/$REPO.git"
else
  git remote add origin "https://x-access-token:${TOKEN}@github.com/$OWNER/$REPO.git"
fi
git push -u origin HEAD:main
git remote set-url origin "https://github.com/$OWNER/$REPO.git"
echo "تم: https://github.com/$OWNER/$REPO"
