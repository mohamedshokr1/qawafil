# -*- coding: utf-8 -*-
"""مسح أخبار المحافظات: RSS أخبار جوجل لكل محافظة + جلب نص الخبر.

    python3 -m scraper.fetch --governorates الإسماعيلية البحيرة --days 45 --out data/articles.json
    python3 -m scraper.fetch --urls https://... --out data/articles.json

لا يحتاج أي مكتبة خارجية. النتيجة ملف JSON بنفس شكل ما يقرأه pipeline.py.
"""
import argparse, html, json, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; QawafilBot/1.0; +https://github.com/mohamedshokr1/qawafil)"
RSS = ("https://news.google.com/rss/search?q={q}&hl=ar&gl=EG&ceid=EG:ar")

QUERIES = {
    "الإسماعيلية": ['"قوافل طبية" الإسماعيلية', '"قافلة طبية" الإسماعيلية'],
    "البحيرة": ['"قوافل طبية" البحيرة', '"خطة القوافل" البحيرة'],
    "الشرقية": ['"قوافل طبية" الشرقية', '"قافلة طبية" الشرقية'],
    "الدقهلية": ['"قوافل طبية" الدقهلية', '"قافلة طبية" الدقهلية'],
}


def get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    for enc in ("utf-8", "cp1256", "windows-1256"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "ignore")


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
    a = ap.parse_args()

    found, seen = [], set()
    for gov in a.governorates:
        for q in QUERIES.get(gov, ['"قوافل طبية" ' + gov]):
            try:
                for it in rss_items(q, a.days):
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

    out = []
    for it in found:
        try:
            it["text"] = article_text(it["url"])
        except Exception as e:
            print("جلب فشل:", it["url"], e, file=sys.stderr)
            continue
        if len(it.get("text", "")) > 300 and "قوافل" in it["text"] or "قافلة" in it.get("text", ""):
            out.append(it)
        time.sleep(1)

    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("حُفظ", len(out), "خبرًا في", a.out)


if __name__ == "__main__":
    main()
