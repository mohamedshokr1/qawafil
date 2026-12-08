# -*- coding: utf-8 -*-
"""مسح أخبار المحافظات: RSS أخبار جوجل لكل محافظة + جلب نص الخبر.

    python3 -m scraper.fetch --governorates الإسماعيلية البحيرة --days 45 --out data/articles.json
    python3 -m scraper.fetch --urls https://... --out data/articles.json

لا يحتاج أي مكتبة خارجية. النتيجة ملف JSON بنفس شكل ما يقرأه pipeline.py.
"""
import argparse, html, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; QawafilBot/1.0; +https://github.com/mohamedshokr1/qawafil)"
RSS = ("https://news.google.com/rss/search?q={q}&hl=ar&gl=EG&ceid=EG:ar")

from .arabic import GOVERNORATES as ALL_GOVERNORATES

# استعلامين لكل محافظة: «قوافل طبية» و«قافلة طبية». تغطية كل محافظات مصر.
QUERIES = {g: ['"قوافل طبية" %s' % g, '"قافلة طبية" %s' % g] for g in ALL_GOVERNORATES}
# محافظات بنجرّب معاها صيغة تانية كمان لأن إعلاناتها بتتكتب بالاسم ده
QUERIES["البحيرة"] = ['"قوافل طبية" البحيرة', '"خطة القوافل" البحيرة']


RETRY_CODES = (429, 500, 502, 503, 504)


def get(url, timeout=20, tries=3):
    """طلب واحد بمحاولات إعادة: 429 أو خطأ سيرفر → انتظار متزايد ثم محاولة تانية."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
            for enc in ("utf-8", "cp1256", "windows-1256"):
                try:
                    return raw.decode(enc)
                except UnicodeDecodeError:
                    continue
            return raw.decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in RETRY_CODES and i < tries - 1:
                time.sleep(4 * (i + 1))
                continue
            raise
        except Exception as e:  # مهلة، انقطاع، DNS
            last = e
            if i < tries - 1:
                time.sleep(2 * (i + 1))
                continue
            raise
    raise last


class TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "footer", "header", "aside", "form"}

    def __init__(self):
        super().__init__()
        self.parts, self.skip, self.in_p = [], 0, False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag in ("p", "h1", "h2", "h3", "li", "div"):
            self.in_p = True
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and self.in_p and data.strip():
            self.parts.append(data.strip() + " ")

    def text(self):
        t = "".join(self.parts)
        return re.sub(r"\n{2,}", "\n", re.sub(r"[ \t]{2,}", " ", t)).strip()


def article_text(url):
    doc = get(url)
    ex = TextExtractor()
    ex.feed(doc)
    txt = ex.text()
    if len(txt) < 400:  # بعض الصفحات تخفي النص في JSON
        txt = html.unescape(re.sub(r"<[^>]+>", " ", doc))
        txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def rss_items(query, days):
    cutoff = datetime.now() - timedelta(days=days)
    doc = get(RSS.format(q=urllib.parse.quote(query)))
    items = []
    for m in re.finditer(r"<item>(.*?)</item>", doc, re.S):
        block = m.group(1)
        title = re.search(r"<title>(.*?)</title>", block, re.S)
        link = re.search(r"<link>(.*?)</link>", block, re.S)
        pub = re.search(r"<pubDate>(.*?)</pubDate>", block, re.S)
        src = re.search(r"<source[^>]*>(.*?)</source>", block, re.S)
        if not (title and link):
            continue
        try:
            when = datetime.strptime(pub.group(1)[5:16].strip(), "%d %b %Y")
        except Exception:
            when = datetime.now()
        if when < cutoff:
            continue
        items.append({"title": html.unescape(title.group(1)).strip(),
                      "url": html.unescape(link.group(1)).strip(),
                      "published_at": when.date().isoformat(),
                      "source": html.unescape(src.group(1)).strip() if src else ""})
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--governorates", nargs="*", default=[])
    ap.add_argument("--urls", nargs="*", default=[])
    ap.add_argument("--days", type=int, default=45)
    ap.add_argument("--out", default="data/articles.json")
    ap.add_argument("--max-articles", type=int, default=40, help="حد أقصى لعدد الأخبار في الجلسة الواحدة")
    a = ap.parse_args()

    # نصوص جاهزة من تشغيل سابق: منعيدش جلبها، ومنضيّعش شغل لو الجلسة اتقطعت
    done = {}
    try:
        with open(a.out, encoding="utf-8") as f:
            for it in json.load(f):
                if it.get("url") and it.get("text"):
                    done[it["url"]] = it
    except Exception:
        pass
    if done:
        print("نصوص محفوظة من قبل:", len(done))

    found, seen = [], set()
    for gov in a.governorates:
        for q in QUERIES.get(gov, ['"قوافل طبية" ' + gov]):
            try:
                items = rss_items(q, a.days)
                print("RSS:", q, "→", len(items), "خبر")
                for it in items:
                    if it["url"] in seen:
                        continue
                    seen.add(it["url"])
                    it["governorate_hint"] = gov
                    found.append(it)
            except Exception as e:
                print("RSS فشل:", q, e, file=sys.stderr)
            time.sleep(1)
    for u in a.urls:
        found.append({"url": u, "title": "", "source": "", "published_at": date.today().isoformat()})

    # نبدأ من المحفوظ: لو الشبكة فشلت الجلسة دي، البيانات القديمة تفضل زي ما هي
    out = list(done.values())
    out_urls = {it["url"] for it in out}
    failed = 0

    def save():
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)

    for it in found:
        if it["url"] in out_urls:
            continue
        if len(out) >= a.max_articles:
            break
        try:
            it["text"] = article_text(it["url"])
        except Exception as e:
            failed += 1
            print("جلب فشل:", it["url"], e, file=sys.stderr)
            continue
        txt = it.get("text", "")
        if len(txt) > 300 and ("قوافل" in txt or "قافلة" in txt):
            out.append(it)
            out_urls.add(it["url"])
            save()  # حفظ بعد كل خبر: الجلسة لو اتقطعت مفيش شغل يضيع
        time.sleep(1)

    if not out:
        print("تحذير: مفيش أي خبر اتجمع — الملف", a.out, "سايب زي ما هو", file=sys.stderr)
        return 1
    save()
    print("حُفظ", len(out), "خبرًا في", a.out, "| فشل جلب:", failed)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
