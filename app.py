import sys
from PyQt6.QtCore import Qt, QDate, QDateTime, QTimer, QSize, QLocale
from PyQt6.QtGui import QShortcut, QFont, QFontDatabase
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QDialog, QWidget, QLabel, QPushButton, QLineEdit,
    QPlainTextEdit, QComboBox, QCheckBox, QDateEdit, QDateTimeEdit, QFrame,
    QHBoxLayout, QVBoxLayout, QScrollArea, QProgressBar, QMessageBox, QSizePolicy
)
import tasks
from visuals import Landscape, STYLE, GREEN, MUTED, INK, COLORS, icon

ISO = "yyyy-MM-dd"
STAMP = "yyyy-MM-ddTHH:mm"
RU = QLocale("ru_RU")
CENTER = Qt.AlignmentFlag.AlignCenter


def layout(parent=None, vertical=False, padding=0, gap=10):
    box = (QVBoxLayout if vertical else QHBoxLayout)(parent)
    box.setContentsMargins(*([padding]*4 if isinstance(padding, int) else padding))
    box.setSpacing(gap)
    return box


def label(text, size=14, color=INK, bold=False):
    item = QLabel(text)
    item.setTextFormat(Qt.TextFormat.PlainText)
    item.setStyleSheet(f"font-size:{size}px;color:{color};font-weight:{600 if bold else 400};")
    return item


def button(text, fn, glyph=None, style="flat", color=MUTED, tip=""):
    b = QPushButton(text)
    b.setObjectName(style)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.clicked.connect(lambda: fn())
    if glyph:
        b.setIcon(icon(glyph, color))
        b.setIconSize(QSize(19, 19))
    if tip:
        b.setToolTip(tip)
        b.setAccessibleName(tip)
    return b


def combo(items):
    c = QComboBox()
    c.addItems(items)
    return c


def clear(box):
    while box.count():
        widget = box.takeAt(0).widget()
        if widget:
            widget.hide()
            widget.deleteLater()


class Editor(QDialog):
    def __init__(self, parent, row=None):
        super().__init__(parent)
        self.setWindowTitle("Изменить задачу" if row else "Новая задача")
        self.setMinimumWidth(460)
        box = layout(self, True, 24, 12)
        box.addWidget(label(self.windowTitle(), 23, bold=True))
        self.title = QLineEdit()
        self.title.setPlaceholderText("Что нужно сделать?")
        self.title.setMaxLength(300)
        box.addWidget(self.title)
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Заметки")
        self.notes.setFixedHeight(94)
        box.addWidget(self.notes)
        self.category = combo([""] + parent.categories)
        self.category.setEditable(True)
        self.category.lineEdit().setMaxLength(40)
        self.category.lineEdit().setPlaceholderText("Без категории")
        self.category.setCurrentText(parent.category or "")
        self.priority = combo(tasks.PRIORITIES)
        self.priority.setCurrentIndex(parent.priority.currentIndex()-1 if parent.priority.currentIndex() else 1)
        fields = layout()
        for caption, field in [("Категория", self.category), ("Приоритет", self.priority)]:
            col = layout(vertical=True)
            col.addWidget(label(caption, 13, MUTED))
            col.addWidget(field)
            fields.addLayout(col, 1)
        box.addLayout(fields)
        self.date = QDateEdit(QDate.currentDate().addDays(int(parent.view == 2)))
        self.alarm = QDateTimeEdit(QDateTime.currentDateTime().addSecs(3600))
        self.dated = QCheckBox("Срок")
        self.notify = QCheckBox("Напомнить")
        for check, edit, fmt in [(self.dated, self.date, "dd.MM.yyyy"),
                                 (self.notify, self.alarm, "dd.MM.yyyy HH:mm")]:
            line = layout()
            line.addWidget(check, 1)
            line.addWidget(edit)
            edit.setCalendarPopup(True)
            edit.setDisplayFormat(fmt)
            edit.setEnabled(False)
            check.toggled.connect(edit.setEnabled)
            box.addLayout(line)
        if row:
            self.title.setText(row["title"])
            self.notes.setPlainText(row["notes"])
            self.category.setCurrentText(row["category"])
            self.priority.setCurrentIndex(row["priority"])
            if row["due"]:
                self.dated.setChecked(True)
                self.date.setDate(QDate.fromString(row["due"], ISO))
            if row["reminder"]:
                self.notify.setChecked(True)
                self.alarm.setDateTime(QDateTime.fromString(row["reminder"], STAMP))
        else:
            self.dated.setChecked(parent.view in (1, 2))
        self.error = label("", 13, "#bf3944")
        box.addWidget(self.error)
        actions = layout()
        actions.addStretch()
        actions.addWidget(button("Отмена", self.reject))
        ok = button("Сохранить", self.accept, style="primary")
        ok.setDefault(True)
        actions.addWidget(ok)
        box.addLayout(actions)
        self.title.setFocus()

    def accept(self):
        if not self.title.text().strip():
            self.error.setText("Введите название задачи")
            return
        if self.notify.isChecked() and self.alarm.dateTime().toString(STAMP) <= QDateTime.currentDateTime().toString(STAMP):
            self.error.setText("Выберите будущее время напоминания")
            return
        self.values = (self.title.text(), self.category.currentText(), self.priority.currentIndex(),
                       self.date.date().toString(ISO) if self.dated.isChecked() else "",
                       self.notes.toPlainText(), self.alarm.dateTime().toString(STAMP) if self.notify.isChecked() else "")
        super().accept()


class Window(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.view, self.category = 0, None
        self.setWindowTitle("Ритм — Список задач")
        self.setWindowIcon(icon("done", GREEN, 48))
        self.resize(1140, 800)
        self.setMinimumSize(980, 650)
        root = QWidget()
        self.setCentralWidget(root)
        row = layout(root, gap=0)
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(244)
        row.addWidget(side)
        bar = layout(side, True, (17, 26, 17, 20), 6)
        logo = layout(padding=(10, 0, 0, 24))
        mark = label("✓", 25, "white", True)
        mark.setFixedSize(38, 38)
        mark.setAlignment(CENTER)
        mark.setStyleSheet(mark.styleSheet()+"background:#087967;border-radius:12px;")
        logo.addWidget(mark)
        logo.addWidget(label("Ритм", 25, bold=True))
        logo.addStretch()
        bar.addLayout(logo)
        bar.addWidget(label("   ОБЗОР", 11, MUTED, True))
        self.nav = layout(vertical=True, gap=3)
        bar.addLayout(self.nav)
        bar.addSpacing(20)
        bar.addWidget(label("   КАТЕГОРИИ", 11, MUTED, True))
        area = QScrollArea()
        area.setWidgetResizable(True)
        holder = QWidget()
        holder.setStyleSheet("background:transparent")
        self.cats = layout(holder, True, gap=2)
        area.setWidget(holder)
        bar.addWidget(area, 1)
        bar.addWidget(button("  Статистика", self.stats, "stats"))
        main = layout(vertical=True, padding=(34, 28, 34, 18), gap=18)
        row.addLayout(main, 1)
        head = layout()
        self.heading = label("", 29, bold=True)
        self.heading.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        head.addWidget(self.heading, 1)
        head.addWidget(button("  Новая задача", self.edit, "plus", "primary", "white", "Создать задачу (Ctrl+N)"))
        main.addLayout(head)
        hero = Landscape()
        hero.setFixedHeight(126)
        hero.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        panel = layout(hero, True, (25, 16, 10, 17), 6)
        self.day = label("", 13, GREEN, True)
        self.summary = label("", 21, "#10443f", True)
        self.progress = QProgressBar()
        self.progress.setFixedSize(250, 8)
        self.progress.setTextVisible(False)
        for w in (self.day, self.summary, self.progress):
            panel.addWidget(w)
        main.addWidget(hero)
        line = layout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск задач")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icon("search"), QLineEdit.ActionPosition.LeadingPosition)
        line.addWidget(self.search, 1)
        self.priority = combo(["Все приоритеты"] + tasks.PRIORITIES)
        self.sort = combo(["По сроку", "По приоритету", "Сначала новые", "По названию"])
        for c in (self.priority, self.sort):
            line.addWidget(c)
            c.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        main.addLayout(line)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        body = QWidget()
        body.setObjectName("body")
        body.setStyleSheet("#body{background:transparent}")
        self.cards = layout(body, True, gap=10)
        self.scroll.setWidget(body)
        main.addWidget(self.scroll, 1)
        QShortcut("Ctrl+N", self, activated=self.edit)
        QShortcut("Ctrl+F", self, activated=self.search.setFocus)
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(15000)
        QTimer.singleShot(500, self.tick)

    def tick(self):
        alerts = tasks.alarms(self.db)
        if alerts or self.today != QDate.currentDate().toString(ISO):
            self.refresh()
        if alerts:
            QMessageBox.information(self, "Напоминание", "Пора выполнить задачи\n\n" + "\n".join(alerts))

    def edit(self, row=None):
        dialog = Editor(self, row)
        if dialog.exec():
            uid = tasks.save(self.db, *dialog.values, uid=row["id"] if row else None)
            self.refresh()
            if not row:
                if uid not in self.items:
                    self.priority.setCurrentIndex(0)
                    self.navigate(0)
                self.cards.activate()
                self.scroll.ensureWidgetVisible(self.items[uid])

    def toggle(self, row):
        with self.db:
            self.db.execute("UPDATE tasks SET done=1-done WHERE id=?", (row["id"],))
        self.refresh()

    def delete(self, row):
        confirm = QMessageBox(self)
        confirm.setWindowTitle("Удалить задачу?")
        confirm.setTextFormat(Qt.TextFormat.PlainText)
        confirm.setText(row["title"])
        remove = confirm.addButton("Удалить", QMessageBox.ButtonRole.DestructiveRole)
        confirm.setDefaultButton(confirm.addButton("Отмена", QMessageBox.ButtonRole.RejectRole))
        confirm.exec()
        if confirm.clickedButton() == remove:
            with self.db:
                self.db.execute("DELETE FROM tasks WHERE id=?", (row["id"],))
            self.refresh()

    def stats(self):
        lines = [f"{v} — {sum(tasks.matches(r, i, self.today) for r in self.rows)}"
                 for i, v in enumerate(tasks.VIEWS)]
        lines.append(f"Без срока — {sum(not r['due'] and not r['done'] for r in self.rows)}")
        QMessageBox.information(self, "Статистика", "\n".join(lines))

    def navigate(self, view, category=None):
        self.view, self.category = view, category
        self.search.clear()
        self.refresh()
        self.scroll.verticalScrollBar().setValue(0)

    def link(self, title, count, view, category=None, glyph=None, color=None):
        active = (view, category) == (self.view, self.category)
        b = button("", lambda: self.navigate(view, category), glyph, color=GREEN if active else MUTED, tip=title)
        b.setFixedHeight(42)
        bg = "#ddf3ec" if active else "transparent"
        b.setStyleSheet(f"QPushButton#flat{{background:{bg};text-align:left;padding-left:12px}}"
                        "QPushButton#flat:hover{background:#e8f5f2}")
        line = layout(b, padding=(40, 0, 13, 0))
        if color:
            dot = QLabel(b)
            dot.setGeometry(16, 16, 10, 10)
            dot.setStyleSheet(f"background:{color};border-radius:5px")
        text = label(title, 14, GREEN if active else INK, active)
        text.setText(text.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 122))
        line.addWidget(text, 1)
        line.addWidget(label(str(count), 13, GREEN if active else MUTED, active))
        (self.cats if color else self.nav).addWidget(b)

    def refresh(self):
        date = QDate.currentDate()
        self.today = date.toString(ISO)
        self.day.setText(RU.toString(date, "dddd, d MMMM").capitalize())
        self.rows = rows = self.db.execute("SELECT * FROM tasks").fetchall()
        self.categories = list(dict.fromkeys(tasks.CATEGORIES + [r["category"] for r in rows if r["category"]]))
        if self.category and self.category not in self.categories:
            self.category = None
        self.heading.setText(self.heading.fontMetrics().elidedText(self.category or tasks.VIEWS[self.view],
                                                                    Qt.TextElideMode.ElideRight, max(400,self.width()-550)))
        done = sum(r["done"] for r in rows)
        self.summary.setText(f"Выполнено {done} из {len(rows)}" if rows else "Запланируйте первую задачу")
        self.progress.setValue(round(100*done/max(1, len(rows))))
        for box in (self.nav, self.cats, self.cards):
            clear(box)
        for i, glyph in enumerate(["list", "today", "next", "late", "done"]):
            self.link(tasks.VIEWS[i], sum(tasks.matches(r, i, self.today) for r in rows), i, glyph=glyph)
        for i, category in enumerate(self.categories):
            self.link(category, sum(r["category"] == category for r in rows), 0, category,
                      color=COLORS[i % len(COLORS)])
        self.cats.addStretch()
        visible = tasks.select(rows, self.today, self.view, self.category, self.search.text(),
                               self.priority.currentIndex(), self.sort.currentIndex())
        self.items = {}
        for r in visible:
            card = self.card(r)
            self.items[r["id"]] = card
            self.cards.addWidget(card)
        if not visible:
            self.cards.addStretch()
            text = "Ничего не найдено" if self.search.text() or self.priority.currentIndex() else "Здесь пока нет задач"
            self.cards.addWidget(label(text, 18, MUTED, True), 0, CENTER)
            if self.search.text() or self.priority.currentIndex():
                self.cards.addWidget(button("Сбросить фильтры", self.reset), 0, CENTER)
            else:
                self.cards.addWidget(button("  Добавить задачу", self.edit, "plus", color=GREEN), 0, CENTER)
        self.cards.addStretch()

    def reset(self):
        self.priority.setCurrentIndex(0)
        self.search.clear()

    def card(self, r):
        card = QFrame()
        card.setObjectName("card")
        line = layout(card, padding=(18, 12, 12, 12), gap=13)
        done = r["done"]
        check = button("", lambda: self.toggle(r), "check" if done else None, "toggle", "white",
                       "Вернуть в работу" if done else "Выполнить")
        check.setFixedSize(23, 23)
        check.setStyleSheet("QPushButton{border-radius:11px;padding:0;" +
                            ("background:#087967;border:none}" if done else "border:2px solid #b5c7c7}") +
                            "QPushButton:hover{border:2px solid #087967}")
        line.addWidget(check)
        col = layout(vertical=True, gap=6)
        title = button("", lambda: self.edit(r), tip=r["title"] + "\n" + r["notes"])
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        title.setFixedHeight(25)
        title.setStyleSheet("QPushButton#flat{padding:0;text-align:left;background:transparent}")
        text = label(r["title"], 16, MUTED if done else INK, True)
        text.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        text.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if done:
            text.setStyleSheet(text.styleSheet()+"text-decoration:line-through;")
        layout(title).addWidget(text)
        col.addWidget(title)
        meta = layout(gap=7)
        if r["category"]:
            color = COLORS[self.categories.index(r["category"]) % len(COLORS)]
            meta.addWidget(label("●", 12, color))
            cat = label("", 13, MUTED)
            cat.setText(cat.fontMetrics().elidedText(r["category"], Qt.TextElideMode.ElideRight, 100))
            meta.addWidget(cat)
            meta.addSpacing(6)
        d = QDate.fromString(r["due"], ISO)
        color = "#c34343" if not done and r["due"] and r["due"] < self.today else MUTED
        def add_icon(name, color):
            w = QLabel()
            w.setPixmap(icon(name, color).pixmap(15, 15))
            meta.addWidget(w)
        add_icon("today", color)
        fmt = "d MMM" if d.year() == QDate.currentDate().year() else "d MMM yyyy"
        caption = {0:"Сегодня", 1:"Завтра", -1:"Вчера"}.get(QDate.currentDate().daysTo(d), RU.toString(d, fmt))
        meta.addWidget(label(caption if r["due"] else "Без срока", 13, color))
        if r["reminder"] and not done:
            add_icon("bell", GREEN)
        meta.addStretch()
        col.addLayout(meta)
        line.addLayout(col, 1)
        p = r["priority"]
        fg, bg = [("#b44740","#ffebe7"),("#99610b","#fff2d6"),("#326ca1","#e8f2ff")][p]
        tag = label(tasks.PRIORITIES[p], 12, fg, True)
        tag.setStyleSheet(tag.styleSheet()+f"background:{bg};border-radius:11px;padding:4px 10px;")
        tag.setFixedHeight(26)
        line.addWidget(tag)
        line.addWidget(button("", lambda: self.edit(r), "edit", tip="Изменить"))
        line.addWidget(button("", lambda: self.delete(r), "delete", tip="Удалить"))
        return card


def application():
    QLocale.setDefault(RU)
    app = QApplication(sys.argv)
    if "Inter" in QFontDatabase.families():
        app.setFont(QFont("Inter"))
    app.setStyleSheet(STYLE)
    return app


if __name__ == "__main__":
    app = application()
    db = tasks.connect()
    window = Window(db)
    window.show()
    app.exec()
    db.close()
