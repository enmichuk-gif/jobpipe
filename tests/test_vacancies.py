import sqlite3
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from jobpipe.vacancies import connect, ingest_vacancy, normalize_url, validate_payload


class VacancyTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.db = connect(Path(self.temp.name) / "test.sqlite3")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def test_ingest_and_repeat_is_idempotent(self):
        first = ingest_vacancy(self.db, {
        "source": "hh", "source_url": "https://HH.ru/vacancy/42?utm_source=telegram",
        "title": "Product manager", "company": "Example",
        "requirements": {"must_have": ["SQL"]},
        "responsibilities": ["Разрабатывать функционал", "Писать тесты"],
    })
        second = ingest_vacancy(self.db, {
        "source": "hh", "source_url": "https://hh.ru/vacancy/42", "title": "Updated title",
        "responsibilities": ["Обновлённый функционал"],
    })
        self.assertEqual(first["vacancy_id"], second["vacancy_id"])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vacancies").fetchone()[0], 1)
        self.assertEqual(self.db.execute("SELECT title FROM vacancies").fetchone()[0], "Updated title")
        row = self.db.execute("SELECT responsibilities_json FROM vacancies").fetchone()[0]
        self.assertEqual(row, '["Обновлённый функционал"]')

    def test_external_id_is_dedupe_identity(self):
        a = ingest_vacancy(self.db, {"source": "board", "external_id": "abc", "title": "Role"})
        b = ingest_vacancy(self.db, {"source": "board", "external_id": "abc", "title": "Role v2"})
        self.assertEqual(a["vacancy_id"], b["vacancy_id"])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vacancies").fetchone()[0], 1)

    def test_responsibilities_saved_and_updated(self):
        first = ingest_vacancy(self.db, {
            "source": "hh", "source_url": "https://hh.ru/vacancy/7", "title": "Role",
            "responsibilities": ["Вести проект"],
        })
        row = self.db.execute("SELECT responsibilities_json FROM vacancies").fetchone()[0]
        self.assertEqual(row, '["Вести проект"]')
        second = ingest_vacancy(self.db, {
            "source": "hh", "source_url": "https://hh.ru/vacancy/7", "title": "Role",
            "responsibilities": ["Вести проект", "Вести документацию"],
        })
        row = self.db.execute("SELECT responsibilities_json FROM vacancies").fetchone()[0]
        self.assertEqual(row, '["Вести проект", "Вести документацию"]')
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vacancies").fetchone()[0], 1)

    def test_invalid_payload_rejected(self):
        for payload in (None, [], {}, {"source": "hh"}, {"source": "", "title": "Role"},
                        {"source": "hh", "responsibilities": 123, "title": "Role"},
                        {"source": "hh", "responsibilities": ["Вести проект", 5], "title": "Role"}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                ingest_vacancy(self.db, payload)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM vacancies").fetchone()[0], 0)

    def test_bad_url_and_salary_rejected(self):
        with self.assertRaisesRegex(ValueError, "source_url"):
            validate_payload({"source": "hh", "source_url": "javascript:alert(1)", "title": "Role"})
        with self.assertRaisesRegex(ValueError, "salary_from"):
            validate_payload({"source": "hh", "salary_from": "many", "title": "Role"})

    def test_url_normalization_drops_tracking_parameters(self):
        self.assertEqual(normalize_url("HTTPS://HH.RU/vacancy/42/?utm_campaign=x&b=2&a=1#part"),
                         "https://hh.ru/vacancy/42?a=1&b=2")


if __name__ == "__main__":
    unittest.main()
