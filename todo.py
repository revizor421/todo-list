"""Консольный список задач с локальным хранилищем."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path


def run(db, action, value=None):
    db.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0, 1))
    )""")
    if action == "add":
        if not value.strip():
            raise ValueError("Введите название задачи")
        db.execute("INSERT INTO tasks(title) VALUES (?)", (value.strip(),))
    elif action in ("done", "delete"):
        sql = ("UPDATE tasks SET done=1 WHERE id=?" if action == "done"
               else "DELETE FROM tasks WHERE id=?")
        if not db.execute(sql, (value,)).rowcount:
            raise ValueError("Задача не найдена")
    return db.execute("SELECT id, title, done FROM tasks ORDER BY done, id").fetchall()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("add").add_argument("value", metavar="TITLE")
    commands.add_parser("list")
    for action in ("done", "delete"):
        commands.add_parser(action).add_argument("value", type=int, metavar="ID")
    args = parser.parse_args()
    path = Path(__file__).with_name("tasks.sqlite3")
    try:
        with closing(sqlite3.connect(path)) as db, db:
            rows = run(db, args.action, getattr(args, "value", None))
    except (ValueError, sqlite3.Error) as error:
        parser.error(str(error))
    if not rows:
        print("Список пуст")
    for number, title, done in rows:
        print(number, "[x]" if done else "[ ]", title)


if __name__ == "__main__":
    main()
