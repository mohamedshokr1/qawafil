# -*- coding: utf-8 -*-
"""يبني صفحة واحدة مستقلة (HTML + CSS + JS + البيانات) من data/convoys.json."""
import base64, json, pathlib, re, datetime

HERE = pathlib.Path(__file__).parent
ROOT = HERE.parent
doc = json.load(open(ROOT / "data" / "convoys.json", encoding="utf-8"))
css = (HERE / "style.css").read_text(encoding="utf-8")


def inline_fonts(text):
    """يحول ملفات الخط إلى data URI عشان الصفحة تفضل ملف واحد بدون طلبات خارجية."""
    def rep(m):
        p = HERE / "fonts" / m.group(1)
        if not p.exists():
            return m.group(0)
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return 'url("data:font/woff2;base64,%s")' % b64
    return re.sub(r'url\("fonts/([^"]+)"\)', rep, text)


css = inline_fonts(css)
js = (HERE / "app.js").read_text(encoding="utf-8")
govs = ["الإسماعيلية", "البحيرة", "الشرقية", "الدقهلية"]
chips = ['<button class="chip" data-gov="الكل" aria-pressed="true">الكل</button>']
for g in govs:
    chips.append('<button class="chip" data-gov="%s" aria-pressed="false">%s</button>' % (g, g))

html = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>قوافل — تقويم القوافل الطبية المجانية في مصر</title>
<meta name="description" content="تقويم القوافل الطبية المجانية في محافظات مصر، مرتب بالمحافظة والتاريخ، وكل قافلة معاها مصدرها من الأخبار المحلية.">
<style>
%CSS%
</style>
</head>
<body>
<div class="wrap">
  <header class="site">
    <h1>قوافل</h1>
    <p class="sub">تقويم القوافل الطبية المجانية في مصر</p>
    <p class="meta">المواعيد مأخوذة من إعلانات مديريات الصحة في الجرايد المحلية. كل قافلة معاها لينك الخبر، والموعد اللي مش مؤكد مكتوب عليه «غير مؤكد». آخر تحديث للبيانات: <span id="stamp">—</span>.</p>
  </header>

  <div class="tools">
    <input type="search" id="q" placeholder="ابحث بالمحافظة أو المركز أو القرية" aria-label="بحث">
    <span class="meta" id="count"></span>
  </div>
  <div class="chips">%CHIPS%</div>

  <main id="list"></main>

  <footer class="site">
    <div class="foot-inner">
      <span class="who">Mohamed Shokr</span>
      <a class="gh" href="https://github.com/mohamedshokr1">github.com/mohamedshokr1</a>
    </div>
    <p class="rights" dir="ltr">© 2026 Mohamed Shokr. All rights reserved.</p>
  </footer>
</div>
<script id="convoy-data" type="application/json">%DATA%</script>
<script>
%JS%
</script>
</body>
</html>
"""
html = html.replace("%CSS%", css).replace("%CHIPS%", "\n    ".join(chips))
html = html.replace("%DATA%", json.dumps(doc, ensure_ascii=False)).replace("%JS%", js)
out = HERE / "index.html"
out.write_text(html, encoding="utf-8")
dist = ROOT / "dist"
dist.mkdir(exist_ok=True)
(dist / "index.html").write_text(html, encoding="utf-8")
print("بُني", out, "و", dist / "index.html", "|", len(html), "حرف |", doc["count"], "قافلة")
