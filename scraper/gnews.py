# -*- coding: utf-8 -*-
"""تحويل لينك جوجل نيوز إلى لينك الخبر الأصلي عند الناشر.

جوجل نيوز RSS بيدي لينكات على news.google.com/rss/articles/...، والصفحة دي
مش نص الخبر. الصفحة فيها توكن (data-n-a-sg + data-n-a-ts) بنستخدمه في نداء
DotsSplashUi اللي بيرجع لينك الناشر الأصلي. لو فشل، بنرجع None ونسجّل الفشل،
ومنخمّنش لينك.
"""
import json
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (compatible; QawafilBot/1.0; +https://github.com/mohamedshokr1/qawafil)"
BATCH = "https://news.google.com/_/DotsSplashUi/data/batchexecute"

ARTICLE_RE = re.compile(r"/articles/([^?]+)")
SG_RE = re.compile(r'data-n-a-sg="([^"]+)"')
TS_RE = re.compile(r'data-n-a-ts="([^"]+)"')


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "ar,en"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def decode(url, timeout=20):
    """لينك جوجل نيوز → لينك الناشر، أو None لو مش عرفنا."""
    m = ARTICLE_RE.search(url)
    if not m:
        return url if url.startswith("http") and "news.google.com" not in url else None
    aid = m.group(1)
    try:
        page = _get("https://news.google.com/rss/articles/" + aid, timeout)
        sg = SG_RE.search(page)
        ts = TS_RE.search(page)
        if not (sg and ts):
            return None
        inner = json.dumps([
            "garturlreq",
            [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None,
              None, 0, 1], "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0],
            aid, int(ts.group(1)), sg.group(1),
        ])
        body = urllib.parse.urlencode({"f.req": json.dumps([[[ "Fbv4je", inner ]]])}).encode()
        req = urllib.request.Request(
            BATCH, data=body,
            headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "ignore")
        payload = json.loads(raw.split("\n\n", 1)[1])
        target = json.loads(payload[0][2])[1]
        if isinstance(target, str) and target.startswith("http") and "news.google.com" not in target:
            return target
    except Exception:
        return None
    return None


if __name__ == "__main__":
    import sys
    for u in sys.argv[1:]:
        print(u[:60], "->", decode(u))
