# -*- coding: utf-8 -*-
"""التشغيل اليومي: أخبار جديدة → قوافل جديدة → دمج مع الموجود → data/convoys.json.

    python3 -m scraper.daily                    # التشغيل العادي
    python3 -m scraper.daily --dry-run          # يقول هيعمل إيه من غير ما يكتب
    python3 -m scraper.daily --max-new 10       # حد أقصى للأخبار الجديدة في المرة

الاحترام للمصادر: طلب واحد لكل خبر، ثانية ونص انتظار بين كل طلبين،
User-Agent واضح فيه لينك المشروع، وإعادة محاولة بأرقام متزايدة لو السيرفر رفض.
لو الشبكة فشلت خالص، البيانات القديمة بتفضل زي ما هي والبرنامج بيقول كده.
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
from datetime import date

from . import fetch as F
from .gnews import decode
from .arabic import GOVERNORATES as ALL_GOVERNORATES
from .merge import merge
from .pipeline import build
from .quality import gate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLES = os.path.join(ROOT, "data", "articles.json")
CONVOYS = os.path.join(ROOT, "data", "convoys.json")
REVIEW_DIR = os.path.join(ROOT, "data", "review")

SLEEP = 1.5
GOVERNORATES = list(ALL_GOVERNORATES)


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def collect(articles, days=45, max_new=25, quiet=False, governorates=None):
    """يضيف أخبار جديدة على القائمة. بيرجع (عدد الجديد، عدد اللي فشل)."""
    if max_new <= 0:   # جمع مقفول: بناء من الأخبار المحفوظة بس
        return 0, 0

    known = {a.get("url") for a in articles}
    known |= {a.get("google_url") for a in articles if a.get("google_url")}
    known.discard(None)

    found, seen = [], set()
    for gov in (governorates or GOVERNORATES):
        for q in F.QUERIES.get(gov, ['"قوافل طبية" ' + gov]):
            try:
                items = F.rss_items(q, days)
                if not quiet:
                    print("RSS:", q, "→", len(items), "خبر")
            except Exception as e:
                print("RSS فشل:", q, e, file=sys.stderr)
                continue
            for it in items:
                if it["url"] in seen or it["url"] in known:
                    continue
                seen.add(it["url"])
                it["governorate_hint"] = gov
                found.append(it)
            time.sleep(SLEEP)

    added = failed = 0
    for it in found:
        if added >= max_new:
            print("وصلنا الحد الأقصى للأخبار الجديدة في المرة دي:", max_new)
            break
        real = decode(it["url"])
        if not real or real in known:
            failed += 0 if real else 1
            time.sleep(SLEEP)
            continue
        try:
            text = F.article_text(real)
        except Exception as e:
            failed += 1
            print("جلب فشل:", real, e, file=sys.stderr)
            time.sleep(SLEEP)
            continue
        time.sleep(SLEEP)
        if len(text) <= 300 or not ("قوافل" in text or "قافلة" in text):
            continue
        articles.append({
            "title": it.get("title", ""),
            "url": real,
            "google_url": it["url"],
            "source": it.get("source", ""),
            "published_at": it.get("published_at", date.today().isoformat()),
            "governorate_hint": it.get("governorate_hint"),
            "text": text,
        })
        known.add(real)
        known.add(it["url"])
        added += 1
        save_json(ARTICLES, articles)  # حفظ بعد كل خبر: لو الجلسة اتقطعت مفيش شغل يضيع
        if not quiet:
            print("خبر جديد:", it.get("title", "")[:70], "|", real[:70])
    return added, failed


def publishable(convoys, today, include_past=False):
    """القوافل اللي ينفع تتنشر: مكان مفهوم وتاريخ في النطاق ومصدر منشور."""
    # include_past = إعادة بناء: بنقبل اللي خلص كمان، بس بيفضل لازم مكان مفهوم ومصدر
    return gate(convoys, today, allow_past=include_past)


def prune_articles(articles, keep_days):
    """بنشيل نصوص الأخبار القديمة: مش ممكن تخدم قافلة جاية، وبنتجنب تكبير الريبو."""
    from datetime import timedelta
    cutoff = (date.today() - timedelta(days=keep_days)).isoformat()
    kept = [a for a in articles if (a.get("published_at") or "") >= cutoff]
    return kept, len(articles) - len(kept)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=45)
    ap.add_argument("--max-new", type=int, default=25)
    ap.add_argument("--keep-past-days", type=int, default=180)
    ap.add_argument("--include-past", action="store_true",
                    help="ضيف كمان القوافل اللي خلصت (الافتراضي: النهاردة والجاي بس)")
    ap.add_argument("--keep-articles-days", type=int, default=90,
                    help="نصوص الأخبار الأقدم من كده بتتشال من data/articles.json")
    ap.add_argument("--governorates", nargs="*", default=[],
                    help="اقصر الجمع على محافظات معيّنة (افتراضي: كل المحافظات)")
    ap.add_argument("--rebuild", action="store_true",
                    help="ابنِ البيانات من الأول من الأخبار المحفوظة (تصحيح، مش التشغيل اليومي)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    articles = load_json(ARTICLES, [])
    articles, pruned = prune_articles(articles, a.keep_articles_days)
    if pruned:
        print("شال %d خبر قديم من الكاش" % pruned)
    before = len(articles)
    added, failed = collect(articles, a.days, a.max_new, governorates=a.governorates)
    print("أخبار: %d قبل → %d بعد (جديد %d، فشل %d)" % (before, len(articles), added, failed))

    today = date.today()
    review = []
    convoys, rejected = publishable(build(articles, today=today, review=review), today, a.include_past)
    # ملف مراجعة: كل اللي اترفض وليه، عشان يتراجع بالإيد
    os.makedirs(REVIEW_DIR, exist_ok=True)
    review_path = os.path.join(REVIEW_DIR, "rejected-%s.json" % today.isoformat())
    save_json(review_path, {"generated_at": today.isoformat(), "count": len(review), "items": review})
    print("مراجعة: %d سجل مرفوض اتحفظوا في %s" % (len(review), review_path))
    print("اتجاهل %d قافلة من الاستخراج (مكان مش مفهوم أو تاريخ بره النطاق أو خلصت)" % len(rejected))
    for c, why in rejected[:6]:
        print("  - %s | %s %s..%s | %s / %s" % (why, c.get("governorate"), c.get("date_from"),
                                                c.get("date_to"), c.get("markaz"), c.get("village")))
    existing = {"convoys": []} if a.rebuild else load_json(CONVOYS, {"convoys": []})
    doc, stats = merge(existing, convoys, today=today, keep_past_days=a.keep_past_days)

    old_count = len((existing or {}).get("convoys") or [])
    print("قوافل: %d قبل → %d بعد | جديد %d، محدّث %d، قديم اتشال %d، من غير مصدر %d"
          % (old_count, doc["count"], stats["added"], stats["updated"],
             stats["dropped_past"], stats["skipped_no_source"]))
    print("لسه جاية أو النهاردة:", stats["upcoming"], "| محافظات:", ", ".join(doc["governorates"]))

    if a.dry_run:
        print("dry-run: مفيش كتابة")
        return 0
    save_json(CONVOYS, doc)
    print("كتبنا", CONVOYS)
    return 0


if __name__ == "__main__":
    sys.exit(main())
