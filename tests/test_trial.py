"""Balanced trial sheets for locale relevance evaluation."""
from math import log2
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from runtime import storage
from runtime.dispatch import invoke
from runtime.errors import BusinessError


class TrialCase(TestCase):
    families = ("laid", "wove")
    grades = (0, 0, 0, 0, 0, 3)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "trial.sqlite3"
        with storage.transaction(self.db) as conn:
            for index in range(1, 7):
                conn.execute(
                    "INSERT INTO textures(texture,workshop,family,roughness,weight) VALUES(?,?,?,?,?)",
                    (f"sample{index}", "Workshop", self.families[(index - 1) // 3], 3, 140),
                )
                conn.execute(
                    "INSERT INTO translations(term,texture,language,phrase,confidence,status) "
                    "VALUES(?,?,?,?,?,?)",
                    (f"es-term{index}", f"sample{index}", "es", "trama", 9, "accepted"),
                )
                conn.execute(
                    "INSERT INTO judgments(judgment,language,query_phrase,texture,grade) VALUES(?,?,?,?,?)",
                    (f"es-{index}", "es", "trama", f"sample{index}", self.grades[index - 1]),
                )

    def call(self, command, body, role="operator"):
        return invoke(command, body, role, self.db)

    def rejected(self, status, command, body, role="operator", code=None):
        with self.assertRaises(BusinessError) as response:
            self.call(command, body, role)
        self.assertEqual(response.exception.status, status)
        if code is not None:
            self.assertEqual(response.exception.code, code)

    def open_group(self, group, **extra):
        return self.call("trial-open", {"group": str(group), "language": "es", "query_phrase": "trama", **extra})

    def family_of(self, texture):
        with storage.transaction(self.db, write=False) as conn:
            return conn.execute("SELECT family FROM textures WHERE texture=?", (texture,)).fetchone()[0]


class BalanceTests(TrialCase):
    def test_six_samples_share_seats_and_leads(self):
        response = self.open_group(1)
        self.assertEqual(response["count"], 6)
        sheets = response["sheets"]
        self.assertEqual([sheet["sheet_no"] for sheet in sheets], [1, 2, 3, 4, 5, 6])
        appearances = {}
        leads = {}
        for sheet in sheets:
            self.assertEqual(sheet["texture_count"], 5)
            self.assertEqual(len(set(sheet["order"])), 5)
            for texture in sheet["order"]:
                appearances[texture] = appearances.get(texture, 0) + 1
            leads[sheet["first"]] = leads.get(sheet["first"], 0) + 1
        self.assertEqual(set(appearances), {f"sample{i}" for i in range(1, 7)})
        self.assertEqual(set(appearances.values()), {5})
        self.assertEqual(leads, {f"sample{i}": 1 for i in range(1, 7)})

    def test_same_box_stays_contiguous_and_boxes_alternate(self):
        sheets = self.open_group(2)["sheets"]
        for sheet in sheets:
            families = [self.family_of(texture) for texture in sheet["order"]]
            runs = [family for position, family in enumerate(families)
                    if position == 0 or families[position - 1] != family]
            self.assertEqual(len(runs), len(set(runs)), sheet["order"])
        self.assertEqual([self.family_of(sheet["first"]) for sheet in sheets],
                         ["laid", "wove", "laid", "wove", "laid", "wove"])

    def test_ten_groups_open_sixty_balanced_sheets(self):
        for group in range(1, 11):
            self.assertEqual(self.open_group(group)["count"], 6)
        self.assertEqual(self.call("trial-group", {"group": "10"}, role="viewer")["count"], 6)

    def test_withdrawn_sample_leaves_complete_five_seat_sheets(self):
        self.assertEqual(self.open_group(3)["count"], 6)
        # Recreate a group opened only halfway, then withdraw one sample.
        cases = {"group": "half", "language": "es", "query_phrase": "trama"}
        for sheet_no in (1, 2, 3):
            self.call("trial-open", {**cases, "sheet": sheet_no})
        self.call("withdraw-texture", {"texture": "sample6", "revision": 1}, role="admin")
        opened = self.call("trial-open", cases)
        self.assertEqual(opened["count"], 6)
        for sheet in opened["sheets"]:
            self.assertEqual(sheet["texture_count"], 5)
        for sheet in opened["sheets"][3:]:
            self.assertNotIn("sample6", sheet["order"])
            self.assertEqual(len(set(sheet["order"])), 5)
        # Sheets opened before the withdrawal keep their original order.
        for sheet_no in (1, 2, 3):
            stored = self.call("trial-sheet", {"group": "half", "sheet": sheet_no}, role="viewer")
            self.assertTrue(stored["reused"])
            self.assertEqual(stored["order"], opened["sheets"][sheet_no - 1]["order"])


class LookupTests(TrialCase):
    def test_lookup_returns_the_recorded_order_and_score(self):
        sheets = self.open_group(1)["sheets"]
        opened = next(sheet for sheet in sheets if "sample6" in sheet["order"])
        stored = self.call("trial-sheet", {"group": "1", "sheet": opened["sheet_no"]}, role="viewer")
        self.assertEqual(stored["order"], opened["order"])
        self.assertEqual(stored["score"], opened["score"])
        grades = {item["texture"]: item["grade"] for item in stored["placements"]}
        actual = [grades[texture] for texture in stored["order"]]
        ideal = sorted(grades.values(), reverse=True)[:5]
        dcg = sum((2 ** value - 1) / log2(position + 2) for position, value in enumerate(actual))
        best = sum((2 ** value - 1) / log2(position + 2) for position, value in enumerate(ideal))
        self.assertAlmostEqual(stored["score"], dcg / best, places=6)

    def test_scores_use_labels_recorded_when_the_sheet_opened(self):
        base = {"group": "4", "language": "es", "query_phrase": "trama"}
        first = self.call("trial-open", {**base, "sheet": 1})
        with storage.transaction(self.db) as conn:
            conn.execute("UPDATE judgments SET grade=3 WHERE judgment='es-1'")
        stored = self.call("trial-sheet", {"group": "4", "sheet": 1}, role="viewer")
        self.assertEqual(stored["score"], first["score"])
        self.assertEqual(stored["grades"], first["grades"])
        later = self.call("trial-open", {**base, "sheet": 3})
        self.assertEqual(later["grades"]["sample1"], 3)
        self.assertTrue(any(item["texture"] == "sample1" and item["grade"] == 3
                            for item in later["placements"]))
        self.assertTrue(any(item["grade"] == 3 for item in later["placements"]))

    def test_retry_by_group_and_sheet_does_not_consume_the_next_seat(self):
        first = self.call("trial-open", {"group": "5", "language": "es", "query_phrase": "trama", "sheet": 1})
        again = self.call("trial-open", {"group": "5", "sheet": 1})
        self.assertTrue(again["reused"])
        self.assertEqual(again["order"], first["order"])
        # The next sheet without a number must still be sheet 2.
        following = self.call("trial-open", {"group": "5"})
        self.assertEqual(following["count"], 6)
        self.assertEqual(following["sheets"][1]["sheet_no"], 2)

    def test_missing_sheet_and_group_are_reported(self):
        self.rejected(404, "trial-sheet", {"group": "1", "sheet": 1}, role="viewer", code="missing_record")
        self.rejected(404, "trial-group", {"group": "1"}, role="viewer", code="missing_record")

    def test_viewer_cannot_open_sheets(self):
        self.rejected(403, "trial-open", {"group": "1", "language": "es", "query_phrase": "trama"},
                      role="viewer", code="forbidden")


class TimingTests(TrialCase):
    def test_at_least_fifty_seven_of_sixty_sheets_are_fast(self):
        from time import perf_counter
        # Warm the module and connection before the measured run.
        self.call("trial-open", {"group": "warm", "language": "es", "query_phrase": "trama", "sheet": 1})
        self.call("trial-sheet", {"group": "warm", "sheet": 1}, role="viewer")
        durations = []
        for group in range(1, 11):
            for sheet_no in range(1, 7):
                start = perf_counter()
                self.call("trial-open", {"group": str(group), "sheet": sheet_no,
                                         "language": "es", "query_phrase": "trama"})
                durations.append((perf_counter() - start) * 1000)
        self.assertEqual(len(durations), 60)
        self.assertGreaterEqual(sum(1 for value in durations if value < 8), 57)
