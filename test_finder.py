import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date, timedelta
from itertools import product

from app import READING_TTL, app
from utils.helpers import calculate_destiny_number, calculate_root_number, get_zodiac_sign
from utils.recommendations import (
    INTENTIONS, NUMBERS, PAIRS, READINGS, SIGNS, STONES, birth_profile, recommend,
)


class ReadingTests(unittest.TestCase):
    def test_sign_boundaries(self):
        names = "Aquarius Pisces Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn".split()
        for i, day in enumerate([20, 19, 21, 20, 21, 21, 23, 23, 23, 23, 22, 22]):
            start = date(2000, i + 1, day)
            self.assertEqual(get_zodiac_sign(start), names[i])
            self.assertEqual(get_zodiac_sign(start - timedelta(days=1)), names[i - 1])

    def test_master_numbers(self):
        for day, expected in [(11, 11), (22, 22), (29, 11), (28, 1), (19, 1)]:
            self.assertEqual(calculate_root_number(date(2000, 2, day)), expected)
        for dob, expected in [('1990-01-09', 11), ('1990-01-02', 22), ('1990-04-19', 33)]:
            self.assertEqual(calculate_destiny_number(dob), expected)

    def test_data_coverage(self):
        keys = set("1 2 3 4 5 6 7 8 9 11 22 33".split())
        self.assertEqual(set(NUMBERS), keys)
        self.assertEqual(set(PAIRS), {f"{a},{b}" for a, b in product(keys, repeat=2)})
        for mapping in (NUMBERS, SIGNS, PAIRS):
            for stones in mapping.values():
                self.assertTrue(stones)
                self.assertFalse(set(stones) - STONES.keys())
        for key, goal in INTENTIONS.items():
            self.assertEqual(len(goal["choices"]), 3)
            for stone in goal["choices"]:
                self.assertEqual(recommend(key, date(2000, 1, 4), stone)["primary"]["name"], stone)

    def test_combined_evidence_and_tie_order(self):
        for day, expected in [(1, "Green Aventurine"), (4, "Green Aventurine"), (8, "Pyrite")]:
            result = recommend("Wealth", date(2000, 1, day))
            self.assertEqual(result["primary"]["name"], expected)
            stones = [result["primary"], *result["alternatives"], result["companion"]]
            self.assertEqual(len({s["name"] for s in stones}), len(stones))
        self.assertNotIn("product", recommend("Wealth", date(2000, 1, 8))["primary"])

    def test_reading_depends_on_order_and_not_shopping_preferences(self):
        texts = [row["personality"] for row in READINGS.values()]
        self.assertEqual(len(set(texts)), 144)
        self.assertTrue(all(text.strip() for text in texts))
        self.assertNotEqual(READINGS["1,7"]["personality"], READINGS["7,1"]["personality"])
        birth = date(2000, 2, 29)
        love = recommend("Love", birth)
        growth = recommend("Growth", birth, "Peridot")
        self.assertEqual(love["profile"]["personality"], READINGS["11,6"]["personality"])
        self.assertEqual(love["profile"], growth["profile"])
        self.assertNotEqual(love["question"], growth["question"])
        self.assertIsNone(recommend("Health")["question"])
        for guide in INTENTIONS.values():
            self.assertEqual(set(guide["by_destiny"]), set(NUMBERS))
            self.assertEqual(set(guide["by_destiny"].values()), set(guide["choices"]))
            self.assertEqual(set(guide["questions"]), set(NUMBERS))
            self.assertEqual(set(guide["context"]), set(guide["choices"]))

    def test_preference_then_overlap_then_theme(self):
        # Three equal hits on this date. Destiny 4 breaks the tie for Abundance.
        birth = date(2000, 1, 1)
        tie = recommend("Wealth", birth)
        self.assertEqual(tie["basis"], "theme")
        self.assertEqual(len(tie["tied"]), 3)
        self.assertEqual(tie["primary"]["name"], "Green Aventurine")
        missing = recommend("Love", birth)
        self.assertEqual(missing["basis"], "theme")
        self.assertEqual(missing["primary"]["reasons"], [])
        self.assertEqual(missing["primary"]["name"], "Rhodonite")
        self.assertEqual(recommend("Love")["basis"], "intention")
        direct = recommend("Wealth", date(2000, 1, 8))
        self.assertEqual(direct["basis"], "overlap")
        self.assertEqual(direct["primary"]["name"], "Pyrite")
        explicit = recommend("Wealth", date(2000, 1, 8), "Citrine")
        self.assertEqual(explicit["basis"], "focus")
        self.assertEqual(explicit["primary"]["name"], "Citrine")

    def test_repeated_lists_count_once(self):
        for birth in [date(2000, 3, 7), date(2000, 7, 1), date(1990, 1, 2)]:
            groups = birth_profile(birth)["groups"]
            self.assertEqual(len(groups), len(set(map(frozenset, groups.values()))))
            self.assertIn("Root", " ".join(groups))
            self.assertIn("Destiny", " ".join(groups))


class FinderTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_crystal_artwork(self):
        folder = Path(app.static_folder) / "crystals"
        for name in STONES:
            filename = name.lower().replace("'", "").replace(" ", "-") + ".webp"
            with self.subTest(stone=name):
                for path in (folder / filename, folder / "thumbs" / filename):
                    self.assertTrue(path.is_file(), path)
                    self.assertEqual(path.read_bytes()[8:12], b"WEBP")

    def test_result_uses_the_matched_stone_image(self):
        for intention, guide in INTENTIONS.items():
            for name in guide["choices"]:
                with self.subTest(stone=name, intention=intention):
                    page = self.client.post("/", data={
                        "intention": intention, "focus": name, "dob": "2000-02-29",
                    }, follow_redirects=True)
                    filename = name.lower().replace("'", "").replace(" ", "-") + ".webp"
                    self.assertIn(f'src="/static/crystals/{filename}"', page.text)
                    self.assertIn('src="/static/crystals/thumbs/', page.text)

    def test_anonymous_and_personalised(self):
        for key in INTENTIONS:
            page = self.client.post("/", data={"intention": key}, follow_redirects=True)
            self.assertEqual(page.status_code, 200)
            self.assertNotIn(b'class="personality"', page.data)
            self.assertNotIn(b'class="reflection"', page.data)
        body = {"intention": "Love", "name": "<b>Anya</b>", "dob": "2000-02-29"}
        page = self.client.post("/", data=body, follow_redirects=True)
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Pisces", page.data)
        self.assertIn(READINGS["11,6"]["personality"].encode(), page.data)
        self.assertIn(INTENTIONS["Love"]["questions"]["11"].encode(), page.data)
        self.assertLess(page.data.index(b'class="personality"'), page.data.index(b'class="product"'))
        self.assertNotIn(b"<b>Anya", page.data)
        self.assertIn(b"&lt;b&gt;Anya", page.data)
        self.assertTrue(page.cache_control.no_store)
        self.assertNotIn("Set-Cookie", page.headers)

    def test_back_and_reload_use_get_only(self):
        answers = {"intention": "Love", "name": "Anya", "dob": "2000-02-29",
                   "focus": "Rose Quartz"}
        response = self.client.post("/", data=answers, base_url="https://localhost")
        self.assertEqual(response.status_code, 303)
        path = response.location
        self.assertRegex(path, r"^/reading/[A-Za-z0-9_-]+$")
        cookie = response.headers["Set-Cookie"]
        for flag in ("Secure", "HttpOnly", "SameSite=Lax", f"Path={path}", f"Max-Age={READING_TTL}"):
            self.assertIn(flag, cookie)
        for private in answers.values():
            self.assertNotIn(private, cookie)
        original = self.client.get(path, base_url="https://localhost")
        self.assertEqual(original.status_code, 200)
        self.assertIn(b"Anya", original.data)
        self.assertIn(b"Pisces", original.data)
        self.assertIn(b"View the Rose Quartz bracelet", original.data)
        self.assertEqual(self.client.get(path, base_url="https://localhost").data, original.data)
        self.assertIsNone(self.client.get("/").request.cookies.get("finder_reading"))

    def test_readings_are_independent(self):
        first = self.client.post("/", data={"intention": "Love"}).location
        second = self.client.post("/", data={"intention": "Health"}).location
        self.assertNotEqual(first, second)
        self.assertIn(b"<h1>Amethyst</h1>", self.client.get(second).data)
        self.assertIn(b"<h1>Rose Quartz</h1>", self.client.get(first).data)
        self.assertNotIn(b'id="reading"', self.client.get("/").data)

    def test_stale_private_or_invalid_readings_return_to_form(self):
        path = self.client.post("/", data={"intention": "Love", "name": "Anya"}).location
        def check_fallback(client):
            page = client.get(path, follow_redirects=True)
            self.assertEqual(page.status_code, 200)
            self.assertIn(b"reading has expired", page.data)
            self.assertNotIn(b"Anya", page.data)
            self.assertNotIn(b'id="reading"', page.data)

        check_fallback(app.test_client())
        with patch("cryptography.fernet.time.time", return_value=4102444800):
            check_fallback(self.client)
        self.client.set_cookie("finder_reading", "invalid", path=path)
        check_fallback(self.client)

    def test_validation(self):
        for data in ({}, {"intention": "Other"}, {"name": "a" * 41},
                     {"focus": "Citrine"}, {"dob": "1900-02-29"},
                     {"dob": "9999-12-31"}, {"dob": "2000-2-3"}, {"dob": "1899-01-01"}):
            fields = {"intention": "Love", **data} if data else {}
            page = self.client.post("/", data=fields)
            self.assertEqual(page.status_code, 422)
            self.assertIn(b'role="alert"', page.data)
            self.assertNotIn(b'id="reading"', page.data)

    def test_error_pages(self):
        self.assertEqual(self.client.get("/test-data").status_code, 404)
        self.assertEqual(self.client.post("/", data={"name": "a" * 20000}).status_code, 413)


if __name__ == "__main__":
    unittest.main()
