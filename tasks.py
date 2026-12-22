"""SQLite storage shared with the original CLI."""
import sqlite3
from pathlib import Path
from datetime import datetime

DB = Path(__file__).with_name("tasks.sqlite3")
CATEGORIES = ["Учёба", "Работа", "Личное", "Дом"]
PRIORITIES = ["Высокий", "Средний", "Низкий"]
VIEWS = ["Все задачи", "Сегодня", "Предстоящие", "Просроченные", "Выполненные"]


def connect(path=DB):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    with db:
        db.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)))""")
        columns = {r[1] for r in db.execute("PRAGMA table_info(tasks)")}
        for key, default in dict(category="''", due="''", priority="1",
                                 notes="''", reminder="''").items():
            if key not in columns:
                kind = 'INTEGER' if key == 'priority' else 'TEXT'
                db.execute(f"ALTER TABLE tasks ADD COLUMN {key} {kind} NOT NULL DEFAULT {default}")
    return db


def save(db, title, category="", priority=1, due="", notes="", reminder="", uid=None):
    if not title.strip():
        raise ValueError("Введите название задачи")
    values = (title.strip(), category.strip(), priority, due, notes.strip(), reminder)
    with db:
        if uid is None:
            return db.execute("""INSERT INTO tasks(title,category,priority,due,notes,reminder)
                VALUES (?,?,?,?,?,?)""", values).lastrowid
        db.execute("""UPDATE tasks SET title=?,category=?,priority=?,due=?,notes=?,reminder=?
            WHERE id=?""", (*values, uid))
    return uid


def matches(row, view, today):
    due = row["due"]
    if view == 0:
        return True
    if row["done"]:
        return view == 4
    return bool(due) and (due == today if view == 1 else due > today if view == 2
                          else due < today if view == 3 else False)


def select(rows, today, view=0, category=None, query="", priority=0, order=0):
    def visible(r):
        return (matches(r, view, today)
                and (category is None or r["category"] == category)
                and (not priority or r["priority"] == priority - 1)
                and query.strip().casefold() in " ".join(
                    r[k] for k in ("title", "category", "notes")).casefold())

    def key(r):
        date = r["due"] or "9999-12-31"
        return (r["done"], (date, r["priority"], -r["id"], r["title"].casefold())[order],
                date, r["priority"], -r["id"])
    return sorted(filter(visible, rows), key=key)


def alarms(db, now=None):
    now = (now or datetime.now()).isoformat(timespec="minutes")
    with db:
        rows = db.execute("""SELECT id,title FROM tasks WHERE done=0
            AND reminder!='' AND reminder<=?""", (now,)).fetchall()
        db.executemany("UPDATE tasks SET reminder='' WHERE id=?", [(r[0],) for r in rows])
    return [r[1] for r in rows]
