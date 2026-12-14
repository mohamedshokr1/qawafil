# -*- coding: utf-8 -*-
"""اختبارات الدمج وبوابة الجودة — بايثون القياسي بس.

    python3 -m unittest discover -s tests -p 'test_*.py' -v
"""
import json
import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scraper.merge import merge          # noqa: E402
from scraper.quality import check, clean_place, gate   # noqa: E402

TODAY = date(2026, 12, 8)


def convoy(**kw):
    c = {
        "governorate": "البحيرة",
        "markaz": "كفر الدوار",
        "village": None,
        "facility": None,
        "date_from": "2026-12-20",
        "date_to": "2026-12-21",
        "date_status": "confirmed",
        "specialties": ["الباطنة"],
        "place_from_context": False,
        "specialties_note": None,
        "place_note": None,
        "services": [],
        "sources": [{"name": "اليوم السابع", "url": "https://example.test/a", "published_at": "2026-12-08"}],
        "status": "upcoming",
        "id": "beheira-2026-12-20-كفر-الدوار",
    }
    c.update(kw)
    return c


class MergeTests(unittest.TestCase):
    def test_new_convoy_is_added(self):
        doc, stats = merge({"convoys": []}, [convoy()], today=TODAY)
        self.assertEqual(doc["count"], 1)
        self.assertEqual(stats["added"], 1)
        self.assertEqual(doc["governorates"], ["البحيرة"])

    def test_same_convoy_is_not_duplicated_and_sources_are_unioned(self):
        old = convoy()
        new = convoy(id="beheira-2026-12-20-other",
                     sources=[{"name": "الجمهورية", "url": "https://example.test/b", "published_at": "2026-12-08"}])
        doc, stats = merge({"convoys": [old]}, [new], today=TODAY)
        self.assertEqual(doc["count"], 1)
        self.assertEqual(stats["added"], 0)
        self.assertEqual(len(doc["convoys"][0]["sources"]), 2)

    def test_same_source_url_is_not_repeated(self):
        doc, _ = merge({"convoys": [convoy()]}, [convoy()], today=TODAY)
        self.assertEqual(len(doc["convoys"][0]["sources"]), 1)

    def test_future_convoy_is_never_dropped_even_if_old_record(self):
        far = convoy(date_from="2027-03-01", date_to="2027-03-02", id="beheira-2027-03-01-x")
        doc, stats = merge({"convoys": [far]}, [], today=TODAY, keep_past_days=1)
        self.assertEqual(doc["count"], 1)
        self.assertEqual(stats["dropped_past"], 0)

    def test_old_past_convoy_is_dropped_but_recent_past_is_kept(self):
        old = convoy(date_from="2026-01-01", date_to="2026-01-02", id="old")
        recent = convoy(date_from="2026-12-06", date_to="2026-12-07", id="recent")
        doc, stats = merge({"convoys": [old, recent]}, [], today=TODAY, keep_past_days=180)
        self.assertEqual([c["id"] for c in doc["convoys"]], ["recent"])
        self.assertEqual(stats["dropped_past"], 1)

    def test_status_is_recomputed_for_every_run(self):
        doc, _ = merge({"convoys": [convoy(date_from="2026-12-08", date_to="2026-12-09")]}, [],
                       today=TODAY)
        self.assertEqual(doc["convoys"][0]["status"], "today")
        doc, _ = merge({"convoys": [convoy(date_from="2026-12-08", date_to="2026-12-09")]}, [],
                       today=date(2026, 12, 10))
        self.assertEqual(doc["convoys"][0]["status"], "past")

    def test_convoy_without_source_is_skipped(self):
        doc, stats = merge({"convoys": []}, [convoy(sources=[])], today=TODAY)
        self.assertEqual(doc["count"], 0)
        self.assertEqual(stats["skipped_no_source"], 1)

    def test_missing_fields_are_filled_from_new_record(self):
        old = convoy(village=None, specialties=[])
        new = convoy(village="زهرة", specialties=["الباطنة", "الأطفال", "الرمد"], id="other")
        doc, _ = merge({"convoys": [old]}, [new], today=TODAY)
        self.assertEqual(doc["convoys"][0]["village"], "زهرة")
        self.assertEqual(len(doc["convoys"][0]["specialties"]), 3)


class QualityTests(unittest.TestCase):
    def test_good_convoy_passes(self):
        ok, why = check(convoy(), TODAY)
        self.assertTrue(ok, why)

    def test_past_convoy_is_rejected(self):
        ok, why = check(convoy(date_from="2026-11-01", date_to="2026-11-02"), TODAY)
        self.assertFalse(ok)
        self.assertIn("خلصت", why)

    def test_out_of_scope_governorate_is_rejected(self):
        ok, _ = check(convoy(governorate="بغداد"), TODAY)
        self.assertFalse(ok)

    def test_garbage_place_is_rejected(self):
        ok, why = check(convoy(markaz=None, village="والقرى"), TODAY)
        self.assertFalse(ok)
        self.assertIn("مكان", why)

    def test_no_source_is_rejected(self):
        ok, why = check(convoy(sources=[]), TODAY)
        self.assertFalse(ok)

    def test_place_cleanup_strips_noise(self):
        self.assertEqual(clean_place("الخفيج يرافقها الدكتور"), "الخفيج")
        self.assertEqual(clean_place("والقرى"), None)
        self.assertEqual(clean_place("كفر الدوار"), "كفر الدوار")

    def test_gate_splits_accepted_and_rejected(self):
        ok, rejected = gate([convoy(), convoy(id="bad", markaz=None, village="الأول")], TODAY)
        self.assertEqual(len(ok), 1)
        self.assertEqual(len(rejected), 1)

    def test_all_27_governorates_are_in_scope(self):
        from scraper.arabic import GOVERNORATES
        self.assertEqual(len(GOVERNORATES), 27)
        for g in GOVERNORATES:
            ok, why = check(convoy(governorate=g), TODAY)
            self.assertTrue(ok, "%s: %s" % (g, why))

    def test_sinai_is_two_separate_governorates(self):
        from scraper.arabic import GOVERNORATES
        self.assertIn("شمال سيناء", GOVERNORATES)
        self.assertIn("جنوب سيناء", GOVERNORATES)
        north, _ = merge({"convoys": []}, [convoy(governorate="شمال سيناء", id="n")], today=TODAY)
        south, _ = merge({"convoys": []}, [convoy(governorate="جنوب سيناء", id="s")], today=TODAY)
        both, stats = merge(north, [convoy(governorate="جنوب سيناء", id="s")], today=TODAY)
        self.assertEqual(north["count"], 1)
        self.assertEqual(south["count"], 1)
        self.assertEqual(both["count"], 2)
        self.assertEqual(stats["added"], 1)


class BuildTests(unittest.TestCase):
    def test_template_is_a_build_shell(self):
        # القالب نفسه مفيهوش بيانات: البناء هو اللي بيحطها من data/convoys.json
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        html = open(os.path.join(root, "site", "index.html"), encoding="utf-8").read()
        self.assertNotIn("const DATA={", html)
        for marker in ("/*DATA*/", "/*APP*/", "/*FONTS*/"):
            self.assertEqual(html.count(marker), 1, marker)

    def test_build_puts_data_and_update_date_in_the_page(self):
        import subprocess
        import sys
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        out = subprocess.run([sys.executable, os.path.join(root, "site", "build.py")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        html = open(os.path.join(root, "dist", "index.html"), encoding="utf-8").read()
        doc = json.load(open(os.path.join(root, "data", "convoys.json"), encoding="utf-8"))
        self.assertIn("const DATA=", html)
        self.assertNotIn("/*DATA*/", html)
        self.assertIn(doc["convoys"][0]["id"], html)
        self.assertIn("آخر تحديث", html)
        self.assertIn(doc["generated_at"][:4], html)

    def test_committed_data_file_is_valid(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        doc = json.load(open(os.path.join(root, "data", "convoys.json"), encoding="utf-8"))
        self.assertEqual(doc["count"], len(doc["convoys"]))
        for c in doc["convoys"]:
            self.assertTrue(c["sources"], c["id"])
            self.assertTrue(c["date_from"] and c["date_to"], c["id"])


if __name__ == "__main__":
    unittest.main()
