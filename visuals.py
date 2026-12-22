from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QPixmap, QIcon, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QLabel

PATHS = {
    "list": "M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1",
    "today": "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4M9 15h5",
    "next": "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4M11 13l3 2-3 2",
    "late": "M12 3a9 9 0 1 1-.01 0M12 7v5l3 2",
    "done": "M12 3a9 9 0 1 1-.01 0M8 12l3 3 5-6",
    "check": "M5 12l5 5L20 6",
    "plus": "M12 5v14M5 12h14",
    "search": "M10 3a7 7 0 1 1-.01 0M15 15l6 6",
    "edit": "M4 16L17 3l4 4L8 20l-5 1zM14 6l4 4",
    "delete": "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7M14 10v7",
    "bell": "M4 17h16l-2-4V9a6 6 0 0 0-12 0v4zM10 20q2 3 4 0",
    "flag": "M5 21V4q4-3 8 0t7 0v10q-4 3-8 0t-7 0",
    "stats": "M5 19v-6M12 19V5M19 19V9",
}
GREEN = "#087967"
INK = "#172f35"
MUTED = "#62747c"
COLORS = ["#8062ce", "#3183cf", "#de8553", "#299a88", "#b96491"]


def render(svg, w, h):
    pix = QPixmap(w * 2, h * 2)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return pix


def icon(name, color=MUTED, size=20):
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
    <path d="{PATHS[name]}" stroke="{color}" stroke-width="1.9" fill="none"
    stroke-linejoin="round" stroke-linecap="round"/></svg>'''
    return QIcon(render(svg, size, size))


class Landscape(QLabel):
    def resizeEvent(self, event):
        w, h = self.width(), self.height()
        trees = "".join(f'<path fill="#11645c" transform="translate({x} {y}) scale({s})" d="M0 0l-7 17h3l-7 13h8v6h6v-6h8L4 17h3Z"/>'
                        for x, y, s in [(234,82,1),(255,67,1.5),(277,87,.9),(341,60,1.9),(368,74,1.4),(315,88,1)])
        self.setPixmap(render(f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">
        <rect width="{w}" height="{h}" rx="16" fill="#dcf4ec"/>
        <g transform="translate({w-400} 0)">
        <circle cx="274" cy="47" r="29" fill="#ffbe58"/>
        <path fill="#ace1d4" d="M0 126Q85 118 140 70T254 78L348 37Q378 26 400 30V111Q400 126 384 126Z"/>
        <path fill="#6ec7b3" d="M57 126L186 70Q220 56 280 87L400 50V110Q400 126 384 126Z"/>
        <path fill="#319e89" d="M80 126Q140 84 207 92T400 65V110Q400 126 384 126Z"/>
        <path fill="#167869" d="M171 126Q232 93 284 99T400 82V110Q400 126 384 126Z"/>
        {trees}
        <path fill="none" stroke="#27695e" stroke-width="2" d="M160 35q6-1 10 5q3-6 10-6M193 25q4 0 7 4q2-4 7-5"/>
        </g></svg>''', w, h))


STYLE = """
QWidget {color:#172f35;font-size:14px;}
QMainWindow, QDialog {background:#f6f8fa;}
QFrame#sidebar, QFrame#card {background:white;border:1px solid #e4e9ec;border-radius:13px;}
QFrame#sidebar {border-radius:0;border-width:0 1px 0 0;}
QFrame#card:hover {border-color:#9fcfc5;}
QLineEdit,QComboBox,QDateEdit,QDateTimeEdit,QPlainTextEdit,QPushButton {
 background:white;border:1px solid #dfe5e8;border-radius:9px;padding:8px 11px;}
QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border-color:#169781;}
QPushButton:hover {background:#eef6f4;}
QPushButton#primary {background:#087967;color:white;font-weight:600;border:0;padding:11px 17px;}
QPushButton#primary:hover {background:#006354;}
QPushButton#flat {border:0;background:transparent;padding:5px;}
QPushButton#flat:hover {background:#e5efee;}
QScrollArea {border:0;background:transparent;}
QScrollBar:vertical {width:7px;background:transparent;}
QScrollBar::handle:vertical {background:#c9d6d7;border-radius:3px;min-height:26px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QProgressBar {background:#b4dfd4;border:0;border-radius:4px;}
QProgressBar::chunk {background:#087967;border-radius:4px;}
QToolTip {color:white;background:#16383c;padding:5px;}
"""
