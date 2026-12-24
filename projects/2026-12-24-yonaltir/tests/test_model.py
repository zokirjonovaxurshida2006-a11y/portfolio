import unittest

from yonaltir.files import DATA, batch, evaluate, load_router
from yonaltir.model import REVIEW, Router, features, normalize


class TextTests(unittest.TestCase):
    def test_uzbek_scripts(self):
        pairs = [
            ("Ўқув режаси", "O‘quv rejasi"),
            ("Ғоя ва таълим", "gʻoya va ta’lim"),
            ("Ҳужжат юклаш", "Hujjat yuklash"),
            ("Ечим, етакчи, поезда", "yechim yetakchi poyezda"),
            ("ЁТОҚХОНАГА", "TTJga"),
            ("Wi-Fi", "wifi"),
        ]
        for a, b in pairs:
            with self.subTest(a=a):
                self.assertEqual(normalize(a), normalize(b))
                self.assertTrue(normalize(a))

    def test_apostrophes(self):
        for mark in "'‘’ʻʼ`":
            self.assertEqual(normalize("TO" + mark + "LOV"), "tolov")

    def test_binary_ngrams_respect_boundaries(self):
        terms = features("abc def")
        self.assertIn("^abc$", terms)
        self.assertNotIn("cde", terms)
        self.assertEqual(terms, features("def abc abc"))
        self.assertEqual(features(""), set())


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_router()

    def test_all_five_routes_and_review(self):
        result = batch(self.model, DATA / "inbox.csv")
        expected = ["moliya", "texnik", "kutubxona", "turar_joy", "oquv"] + [REVIEW] * 3
        self.assertEqual([row[1] for row in result], expected)
        self.assertEqual(result[6][2], "ballar_yaqin")

    def test_no_content(self):
        for message in ("", "😊 123", "Ассалому алайкум!", " \t\n "):
            r = self.model.predict(message)
            self.assertEqual((r.route, r.reason, r.first, r.score),
                             (REVIEW, "matn_yetarli_emas", "", 0))

    def test_new_topic(self):
        r = self.model.predict("zzzzz xxxx")
        self.assertEqual((r.route, r.reason), (REVIEW, "moslik_past"))
        self.assertFalse(r.first or r.second)

    def test_conflicting_clauses(self):
        for text in ("parol va stipendiya", "ПАРОЛ ҲАМДА СТИПЕНДИЯ", "parol? stipendiya"):
            with self.subTest(text=text):
                self.assertEqual(self.model.predict(text).reason, "aralash")

    def test_same_topic_clauses(self):
        self.assertEqual(self.model.predict("Login va parol").route, "texnik")

    def test_ties_are_stable_but_not_assigned(self):
        docs = [("b", "kitob xyz"), ("a", "kitob uvw")]
        a = Router(docs).predict("kitob")
        b = Router(reversed(docs)).predict("kitob")
        self.assertEqual(a, b)
        self.assertEqual(a.score, a.runner_up)
        self.assertEqual((a.route, a.reason, a.first), (REVIEW, "ballar_yaqin", "a"))

    def test_custom_labels_and_small_classes(self):
        model = Router([("bog", "olma"), ("poliz", "qovun")])
        r = model.predict("қовун")
        self.assertEqual(r.route, "poliz")
        self.assertAlmostEqual(r.score, 1.0)
        self.assertEqual(model.predict("olma").route, "bog")

    def test_reject_bad_training(self):
        for docs in ([], [("one", "alpha")], [(REVIEW, "salom"), ("b", "beta")],
                     [("a", "Assalomu alaykum"), ("b", "beta")],
                     [("=bad", "alpha"), ("b", "beta")],
                     [("a", "Kitob olish"), ("b", "олиш КИТОБ")]):
            with self.subTest(docs=docs), self.assertRaises(ValueError):
                Router(docs)

    def test_bundled_holdout_regression(self):
        counts = evaluate(self.model, DATA / "test.csv")
        self.assertEqual(sum(counts.values()), 36)
        self.assertEqual(counts[REVIEW, REVIEW], 6)
        hits = sum(counts[x, x] for x in self.model.labels)
        wrong = sum(n for (a, b), n in counts.items() if a != b and b != REVIEW)
        self.assertGreaterEqual(hits, 23)
        self.assertEqual(wrong, 0)


if __name__ == "__main__":
    unittest.main()
