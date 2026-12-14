"""Native controls and typography for the floating window."""
from pathlib import Path
from functools import lru_cache

from PySide6.QtCore import Qt, QSize, Signal, QRectF, QPoint, QEvent
from PySide6.QtGui import (QIcon, QPixmap, QPainter, QColor, QFont, QFontMetrics,
                           QLinearGradient)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
                               QFrame, QSizePolicy, QToolButton)

TEAL = '#087A62'
GREY = '#667671'
INK = '#142D28'
LINE = '#E5ECE9'
MINT = '#E3F6F0'
HERE = Path(__file__).resolve().parent
ALIGN = Qt.AlignmentFlag
POLICY = QSizePolicy.Policy
STYLE = """
QWidget { font-family:"Microsoft YaHei UI"; color:#142D28; font-size:12px; }
QLabel { background:transparent; border:0; }
QPushButton,QToolButton { border:0; background:transparent; padding:0; border-radius:5px; }
QPushButton:hover,QToolButton:hover { background:#ECF4F1; }
QPushButton:pressed,QToolButton:pressed { background:#DDF0EA; }
QPushButton:disabled,QToolButton:disabled { color:#9DAEA9; }
QToolTip { color:white; background:#183E34; padding:6px; border:0; }
QMenu { background:white; padding:5px; border:1px solid #D9E6E1; }
QMenu::item { padding:7px 24px 7px 12px; border-radius:4px; }
QMenu::item:selected { background:#E8F5F0; }
QMenu::separator { height:1px; background:#DEE7E3; margin:4px 8px; }
QScrollArea { background:transparent; border:0; }
QScrollBar:vertical { width:5px; border:0; background:transparent; }
QScrollBar::handle:vertical { min-height:22px; background:#CDDCD6; border-radius:2px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; }
QCheckBox { spacing:7px; font-size:13px; }
QDoubleSpinBox, QComboBox { border:1px solid #CEDED8; border-radius:5px; padding:5px 8px; background:white; font-size:13px; }
QDoubleSpinBox:focus, QComboBox:focus { border-color:#11866A; }
QDoubleSpinBox:disabled {color:#647970; background:#F5F8F7;}
QComboBox QAbstractItemView { background:white; selection-background-color:#DDF4EB; selection-color:#087A62; }
QPushButton#primary { background:#088068; border-radius:6px; font-weight:600; font-size:13px; color:white; padding:7px 15px; }
QPushButton#primary:hover { background:#076B54; }
QPushButton#link { color:#087A62; font-size:12px; padding:3px 5px; }
"""


@lru_cache(maxsize=128)
def pix(name, color=GREY, size=16, scale=3):
    raw = (HERE / 'icons' / (name + '.svg')).read_bytes().replace(b'currentColor', color.encode())
    img = QPixmap(size * scale, size * scale)
    img.fill(Qt.GlobalColor.transparent)
    qp = QPainter(img)
    QSvgRenderer(raw).render(qp)
    qp.end()
    img.setDevicePixelRatio(scale)
    return img


def brand(n=32):
    pm = QPixmap(n, n)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    grad = QLinearGradient(0, 0, n, n)
    grad.setColorAt(0, QColor('#109D80'))
    grad.setColorAt(1, QColor('#03634E'))
    p.setBrush(grad)
    p.drawRoundedRect(QRectF(0, 0, n, n), n*.26, n*.26)
    raw = (HERE / 'icons/chart-no-axes-combined.svg').read_bytes().replace(b'currentColor', b'white')
    QSvgRenderer(raw).render(p, QRectF(n*.15, n*.15, n*.7, n*.7))
    p.end()
    return pm


def box(direction='h', parent=None, gap=0, margins=(0, 0, 0, 0)):
    layout = (QHBoxLayout if direction == 'h' else QVBoxLayout)(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(gap)
    return layout


def label(text='', size=12, color=INK, weight=400, number=False):
    w = QLabel(text)
    w.setTextFormat(Qt.TextFormat.PlainText)
    w.setStyleSheet(f'color:{color}; font-size:{size}px; font-weight:{weight};'
                    + ('font-family:"Segoe UI";' if number else ''))
    return w


def fit_number(w, text, width, px, color=INK):
    f = QFont("Segoe UI")
    f.setWeight(QFont.Weight.DemiBold)
    f.setPixelSize(px)
    while px > 11 and QFontMetrics(f).horizontalAdvance(text) > width - 3:
        px -= 1
        f.setPixelSize(px)
    w.setStyleSheet(f'color:{color}; font-size:{px}px; font-weight:600; font-family:"Segoe UI";')
    w.setText(text)


def icon_button(name, tip, callback, size=16, color=GREY):
    w = QToolButton()
    w.setAccessibleName(tip)
    w.setToolTip(tip)
    w.setFixedSize(26, 26)
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.setIcon(QIcon(pix(name, color, size)))
    w.setIconSize(QSize(size, size))
    w.clicked.connect(callback)
    return w


def text_button(text, cb, primary=False):
    w = QPushButton(text)
    w.setObjectName('primary' if primary else 'link')
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    w.clicked.connect(cb)
    return w


def rule(vertical=False):
    w = QFrame()
    if vertical:
        w.setFixedWidth(1)
    else:
        w.setFixedHeight(1)
    w.setStyleSheet('background:'+LINE)
    return w


class Segment(QFrame):
    chosen = Signal(int)

    def __init__(self, items, index=0, width=43):
        super().__init__()
        self.setObjectName('segment')
        self.setStyleSheet("""
        QFrame#segment {background:#EFF4F2;border-radius:7px;}
        QPushButton {color:#62716D; font-size:12px; border-radius:5px;}
        QPushButton:hover {color:#142D28; background:#E2EBE7;}
        QPushButton:checked {background:white;color:#087A62; font-weight:600; border:1px solid #DBE7E2;}
        """)
        self.setFixedSize(len(items)*width+4, 27)
        row = box('h', self, 0, (2, 2, 2, 2))
        self.buttons = []
        for i, text in enumerate(items):
            b = QPushButton(text)
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setChecked(i == index)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedSize(width, 23)
            b.clicked.connect(lambda unused=False, n=i: self.chosen.emit(n))
            row.addWidget(b)
            self.buttons.append(b)


class Row(QFrame):
    selected = Signal(str)

    def __init__(self, group, title, sub, stats, drill=False):
        super().__init__()
        self.group, self.drill = group, drill
        self.setFixedHeight(49)
        self.setObjectName('record')
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet('QFrame#record{border-bottom:1px solid #EDF1EF;}'
                           'QFrame#record:hover{background:#F3F9F6;}'
                           'QFrame#record QLabel{background:transparent;}')
        line = box('h', self, 6, (1, 0, 5, 0))
        left = box('v', gap=1)
        left.addStretch()
        a = label('', 12, INK, 600)
        a.setText(a.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 184))
        a.setFixedWidth(186)
        left.addWidget(a)
        b = label('', 11, GREY)
        b.setText(b.fontMetrics().elidedText(sub, Qt.TextElideMode.ElideRight, 184))
        b.setFixedWidth(186)
        left.addWidget(b)
        left.addStretch()
        line.addLayout(left, 1)
        for text, color, width in [(f'{stats.tokens:,}', INK, 94), (stats.text, TEAL, 80)]:
            n = label()
            fit_number(n, text, width, 14, color)
            n.setFixedWidth(width)
            n.setAlignment(ALIGN.AlignRight | ALIGN.AlignVCenter)
            line.addWidget(n)
        if drill:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            arrow = label()
            arrow.setPixmap(pix('chevron-right', GREY, 14))
            line.addWidget(arrow)
        else:
            line.addSpacing(14)
        tip = f'{title}\n{sub}\nToken　{stats.tokens:,}'
        if stats.tokens != stats.missing:
            tip += f'\n输入　{stats.inputs:,}（含缓存 {stats.cached:,}）\n输出　{stats.outputs:,}'
        if stats.cny is not None:
            tip += f'\nAPI 估算　¥{stats.cny:,.4f}'
        if stats.unpriced:
            tip += f'\n未计价　{stats.unpriced:,} Token'
        self.setToolTip(tip)

    def mouseReleaseEvent(self, event):
        if self.drill and event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.selected.emit(self.group)
        super().mouseReleaseEvent(event)

