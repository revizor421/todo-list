import os
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from datetime import datetime
import sqlite3

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import app
import tasks
import todo


class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = app.application()

    def setUp(self):
        self.db = tasks.connect(":memory:")
        self.addCleanup(self.db.close)
        self.w = app.Window(self.db)
        self.w.show()
        self.addCleanup(self.w.close)

    def test_create_edit_toggle_delete(self):
        def fill():
            editor = self.qt.activeModalWidget()
            editor.title.setText("Отчёт")
            editor.dated.setChecked(True)
            editor.category.setCurrentText("Практика")
            editor.accept()
        app.QTimer.singleShot(0, fill)
        self.w.edit()
        self.assertEqual(self.w.rows[0]["category"], "Практика")
        self.w.navigate(1)
        self.assertIn(1, self.w.items)
        def rename():
            editor = self.qt.activeModalWidget()
            editor.title.setText("Сдать отчёт")
            editor.accept()
        app.QTimer.singleShot(0, rename)
        self.w.edit(self.w.rows[0])
        self.assertEqual(self.w.rows[0]["title"], "Сдать отчёт")
        self.w.items[1].findChild(app.QPushButton, "toggle").click()
        self.assertFalse(self.w.items)
        self.w.navigate(4)
        self.w.items[1].findChild(app.QPushButton, "toggle").click()
        self.assertFalse(self.w.items)
        self.w.navigate(0)
        def confirm():
            box = self.qt.activeModalWidget()
            next(b for b in box.buttons() if b.text() == "Удалить").click()
        app.QTimer.singleShot(0, confirm)
        self.w.delete(self.w.rows[0])
        self.assertFalse(self.w.rows)

    def test_filters(self):
        tasks.save(self.db, "Покупки", "Дом", 2, "2001-01-01")
        tasks.save(self.db, "Отчёт", "Учёба", 0, "2099-12-31", "Таблица")
        self.w.sort.setCurrentIndex(1)
        self.assertEqual(list(self.w.items), [2, 1])
        self.w.search.setText("ТАБЛ")
        self.assertEqual(list(self.w.items), [2])
        self.w.navigate(3)
        self.assertEqual(list(self.w.items), [1])
        self.w.navigate(2)
        self.assertEqual(list(self.w.items), [2])
        self.w.priority.setCurrentIndex(3)
        self.assertFalse(self.w.items)

    def test_alarm_once(self):
        tasks.save(self.db, "Тест", reminder="2026-01-01T10:00")
        self.assertFalse(tasks.alarms(self.db, datetime(2026,1,1,9)))
        self.assertEqual(tasks.alarms(self.db, datetime(2026,1,1,10)), ["Тест"])
        self.assertFalse(tasks.alarms(self.db, datetime(2026,1,1,11)))

    def test_old_database(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "old.db"
            db = sqlite3.connect(path)
            with db:
                todo.run(db, "add", "Старая задача")
            db.close()
            db = tasks.connect(path)
            tasks.save(db, "Новая", "Дом")
            db.close()
            db = tasks.connect(path)
            self.assertEqual([r[1] for r in todo.run(db, "list")], ["Старая задача", "Новая"])
            db.close()
