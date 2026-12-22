import sqlite3
import unittest

from todo import run


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_create_and_list(self):
        run(self.db, "add", "  Прочитать книгу  ")
        self.assertEqual(run(self.db, "list"), [(1, "Прочитать книгу", 0)])

    def test_done_last(self):
        run(self.db, "add", "А")
        run(self.db, "add", "Б")
        self.assertEqual(run(self.db, "done", 1), [(2, "Б", 0), (1, "А", 1)])

    def test_delete(self):
        run(self.db, "add", "А")
        self.assertEqual(run(self.db, "delete", 1), [])

    def test_blank(self):
        with self.assertRaises(ValueError):
            run(self.db, "add", "  ")

    def test_missing(self):
        with self.assertRaises(ValueError):
            run(self.db, "done", 42)
