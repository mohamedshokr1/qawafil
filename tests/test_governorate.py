# -*- coding: utf-8 -*-
"""اختبارات نسبة القافلة لمحافظتها: الحالات اللي كسرت في التشغيل الحقيقي.

    python3 -m unittest discover -s tests -p 'test_*.py' -v
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.extract import extract, gov_from_clause   # noqa: E402

TITLE_ONE = "قافلة طبية مجانية بقرية زهرة بكفر الدوار بالبحيرة"
NAV = (" الرئيسية أخبار حوادث رياضة فن سياسة اقتصاد محافظات عاجل "
       "تابعوا آخر أخبار القاهرة 24 عبر Google News "
       "القاهرة الجيزة الإسكندرية الدقهلية الشرقية الغربية المنوفية القليوبية "
       "بورسعيد السويس الإسماعيلية كفر الشيخ دمياط بني سويف الفيوم المنيا "
       "أسيوط سوهاج قنا الأقصر أسوان البحر الأحمر الوادي الجديد مطروح "
       "شمال سيناء جنوب سيناء ")


def article(text, title=TITLE_ONE, hint="البحيرة"):
    return {"url": "https://example.test/a", "source": "مصدر",
            "title": title, "published_at": "2026-12-08", "text": text,
            "governorate_hint": hint}


class GovernorateFromClauseTests(unittest.TestCase):
    def test_nav_template_does_not_change_governorate(self):
        """قالب «أخبار المحافظات» في آخر الصفحة بيلزق محافظات مالهاش علاقة."""
        text = ("تنطلق قافلة طبية مجانية بقرية زهرة بمركز كفر الدوار بالبحيرة "
                "يومي 13 و14 ديسمبر 2026 لتقديم خدمات الكشف والعلاج. " + NAV)
        got = extract(article(text))
        self.assertTrue(got, "المفروض قافلة واحدة على الأقل")
        self.assertEqual({c["governorate"] for c in got}, {"البحيرة"})

    def test_two_governorates_each_convoy_takes_its_own_clause(self):
        """خبر فيه محافظتين: كل قافلة تاخد محافظة جملتها."""
        text = ("تنطلق قافلة طبية بقرية زهرة بمركز كفر الدوار بالبحيرة يومي 13 و14 ديسمبر 2026. "
                "وفي سياق منفصل، تنطلق قافلة طبية بقرية القايات بمركز مطاي بالمنيا يومي 20 و21 ديسمبر 2026.")
        got = extract(article(text, title="قوافل طبية في محافظتين"))
        govs = {c["governorate"] for c in got}
        self.assertEqual(govs, {"البحيرة", "المنيا"}, got)

    def test_clause_without_governorate_is_rejected_and_reviewed(self):
        """جملة مالهاش محافظة وخبر فيه أكتر من محافظة → مفيش تخمين، وبيتسجل للمراجعة."""
        review = []
        text = ("تنطلق قافلة طبية بقرية زهرة بمركز كفر الدوار يومي 13 و14 ديسمبر 2026. "
                "وقافلة أخرى بقرية القايات بمركز مطاي يومي 20 و21 ديسمبر 2026. " + NAV)
        got = extract(article(text, title="قوافل في محافظتين"), review)
        self.assertEqual(got, [], got)
        self.assertTrue(review, "لازم يتحفظ في ملف المراجعة")
        self.assertTrue(all(r["reason"] for r in review))
        self.assertTrue(all(r["clause"] for r in review))

    def test_ambiguous_clause_is_rejected(self):
        """جملة بتسمّي محافظتين مع بعض → مش مثبتة."""
        text = "قافلة طبية مشتركة بين البحيرة والمنوفية يومي 13 و14 ديسمبر 2026."
        got = extract(article(text))
        self.assertEqual(got, [], got)

    def test_gov_from_clause_reports_reason(self):
        g, why = gov_from_clause("قافلة بقرية زهرة بالبحيرة يومي 13 و14 ديسمبر")
        self.assertEqual((g, why), ("البحيرة", "clause"))
        g, why = gov_from_clause("قافلة بقرية زهرة يومي 13 و14 ديسمبر")
        self.assertIsNone(g)
        self.assertIn("no_governorate", why)

    def test_single_governorate_article_allows_row_style_table(self):
        """خبر «خطة القوافل» بيسرد صفوف من غير ما يعيد اسم المحافظة في كل سطر."""
        text = ("أعلنت مديرية الشئون الصحية بالإسماعيلية خطة القوافل الطبية خلال ديسمبر. "
                "5 و6 ديسمبر: مركز أبو صوير. 14 و15 ديسمبر: مركز التل الكبير. "
                "21 و22 ديسمبر: مركز القصاصين. 28 و29 ديسمبر: مركز فايد.")
        got = extract(article(text, title="خطة القوافل الطبية بالإسماعيلية", hint="الإسماعيلية"))
        self.assertGreaterEqual(len(got), 3, got)
        self.assertEqual({c["governorate"] for c in got}, {"الإسماعيلية"})


class TitleAndDateTests(unittest.TestCase):
    """العنوان بيقول مكان، والمكان الحقيقي في النص + تاريخ النشر مش تاريخ القافلة."""

    def test_title_place_never_beats_the_date_clause(self):
        text = ("تنطلق قافلة طبية مجانية بقرية زهرة التابعة لمركز كفر الدوار بالبحيرة "
                "يومي 13 و14 ديسمبر 2026، لتقديم خدمات الكشف والعلاج.")
        got = extract(article(text, title="قافلة طبية مجانية بالإسكندرية",
                              hint="الإسكندرية"))
        self.assertTrue(got)
        self.assertEqual({c["governorate"] for c in got}, {"البحيرة"}, got)
        self.assertEqual({c["date_from"] for c in got}, {"2026-12-13"}, got)

    def test_publish_dateline_is_not_the_event_date(self):
        text = ("الثلاثاء، 08 ديسمبر 2026 04:31 م "
                "تنطلق قافلة طبية بقرية زهرة بمركز كفر الدوار بالبحيرة "
                "يومي 8 و9 ديسمبر الجاري.")
        got = extract(article(text, title="قافلة طبية بالبحيرة",
                              hint="البحيرة"))
        self.assertTrue(got, got)
        self.assertEqual({(c["date_from"], c["date_to"]) for c in got},
                         {("2026-12-08", "2026-12-09")}, got)

    def test_results_article_yields_no_convoy(self):
        """خبر «الكشف على 1254 مواطنًا» قافلة خلصت، مش موعد جاي."""
        text = ("الثلاثاء 8 ديسمبر 2026 "
                "نظمت جامعة قناة السويس قافلة طبية بقرية سرابيوم بالإسماعيلية، "
                "وشملت تخصصات الأطفال والباطنة، ونجحت في توقيع الكشف على 1254 مواطنًا، "
                "واستقبلت الحالات.")
        self.assertEqual(extract(article(text, title="قافلة طبية بقرية سرابيوم",
                                         hint="الإسماعيلية")), [])

    def test_results_article_is_reviewed(self):
        review = []
        text = ("نظمت مديرية الصحة قافلة طبية بالبحيرة، وقدمت خدماتها لـ1200 مواطن، "
                "وشملت الكشف على الأطفال.")
        extract(article(text, title="قافلة طبية بالبحيرة"), review)
        self.assertTrue(review)
        self.assertTrue(any(r["reason"].startswith("results_article") for r in review))


if __name__ == "__main__":
    unittest.main()
