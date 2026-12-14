"""A small, high-DPI weekly or monthly Codex token chart."""

from datetime import date, datetime, timedelta, timezone
from math import floor, log10

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget


def _ceiling(peak: int) -> int:
    unit = 10 ** floor(log10(max(peak, 1)))
    return next(n * unit for n in (1, 2, 3, 4, 5, 6, 8, 10) if n * unit >= peak)


def _scale_label(n: float) -> str:
    for unit, suffix in ((100_000_000, "亿"), (10_000, "万"), (1_000, "千")):
        if n >= unit:
            return f"{n / unit:g}{suffix}"
    return f"{n:g}"


class Trend(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._points = []
        self._selected = None
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumHeight(85)
        self.setAccessibleName("每日 Token 用量")
        self._font = QFont("Microsoft YaHei UI")
        self._font.setPixelSize(11)

    def sizeHint(self):
        return QSize(403, 112)

    def set_data(self, points: list[tuple[date, int, float | None]]):
        new = list(points)
        if new == self._points:
            return
        if self._selected is not None:
            QToolTip.hideText()
            self._selected = None
        self._points = new
        self.setAccessibleDescription("，".join(
            f"{d.month}月{d.day}日 {amount:,} Token" for d, amount, _ in new
        ))
        self.update()

    def _layout(self):
        font = QFontMetricsF(self._font)
        peak = max((p[1] for p in self._points), default=0)
        high = _ceiling(peak)
        ticks = [0]
        if peak:
            if high % 2 == 0:
                ticks.append(high // 2)
            ticks.append(high)
        left = max(24, max(font.horizontalAdvance(_scale_label(t)) for t in ticks) + 9)
        top = font.height() / 2 + 1
        area = QRectF(left, top, max(1, self.width() - left - 4),
                      max(1, self.height() - font.height() - 7 - top))
        return area, high, ticks

    def _point_at(self, pos):
        rect, _, _ = self._layout()
        if not self._points or not rect.left() <= pos.x() < rect.right():
            return None
        return int((pos.x() - rect.left()) * len(self._points) / rect.width())

    def _inspect(self, event, force=False):
        index = self._point_at(event.position())
        if index == self._selected and not force:
            return
        self._selected = index
        self.update()
        if index is None:
            QToolTip.hideText()
            return
        d, amount, cost = self._points[index]
        money = "缺少价格" if cost is None else (
            "低于 ¥0.01" if 0 < cost < 0.01 else f"¥{cost:,.2f}")
        QToolTip.showText(event.globalPosition().toPoint(),
                          f"{d.year}年{d.month}月{d.day}日\n{amount:,} Token\nAPI 估算  {money}",
                          self)

    def mouseMoveEvent(self, event):
        self._inspect(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._inspect(event, True)
            event.accept()
        else:
            super().mousePressEvent(event)

    def leaveEvent(self, event):
        if self._selected is not None:
            self._selected = None
            QToolTip.hideText()
            self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(self._font)
        p.fillRect(self.rect(), QColor("#FFFFFF"))
        area, high, ticks = self._layout()
        ink, accent = QColor("#687873"), QColor("#0B8569")
        metrics = QFontMetricsF(self._font)
        for tick in ticks:
            y = area.bottom() - area.height() * tick / high
            p.setPen(QPen(QColor("#E7EFEC" if tick else "#DAE5E1"), 1))
            p.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            p.setPen(ink)
            p.drawText(QRectF(0, y - 10, area.left() - 8, 20),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                       _scale_label(tick))
        if len(ticks) == 1:
            p.setPen(ink)
            p.drawText(area, Qt.AlignmentFlag.AlignCenter, "这段时间暂无用量")
        if not self._points:
            return

        today = datetime.now(timezone(timedelta(hours=8))).date()
        count = len(self._points)
        step = area.width() / count
        bar_w = min(24, step * (0.62 if count > 10 else 0.5))
        min_gap = metrics.horizontalAdvance("12月28日") + (12 if count > 10 else 4)
        label_slots = min(count, max(2, int(area.width() / min_gap)))
        labels = {round(i * (count - 1) / max(label_slots - 1, 1)) for i in range(label_slots)}
        for i, (d, n, _) in enumerate(self._points):
            x = area.left() + (i + 0.5) * step
            selected = self._selected == i
            if selected:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#EDF8F4"))
                p.drawRoundedRect(QRectF(x - step / 2 + 1, area.top(), step - 2, area.height()), 4, 4)
            if n > 0:
                h = max(2, n * area.height() / high)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(accent if d == today or selected else QColor("#8FD8BE"))
                bar = QRectF(x - bar_w / 2, area.bottom() - h, bar_w, h)
                r = min(4, bar_w / 2, h / 2)
                p.drawRoundedRect(bar, r, r)
                p.fillRect(QRectF(bar.left(), bar.bottom() - r, bar.width(), r), p.brush())
            if i in labels:
                text = "今天" if d == today else (
                    f"{d.month}月{d.day}日" if i == 0 or count > 10 else f"{d.day}日")
                w = metrics.horizontalAdvance(text) + 2
                start = min(max(0, x - w / 2), self.width() - w)
                p.setPen(accent if d == today or selected else ink)
                p.drawText(QRectF(start, area.bottom() + 4, w, metrics.height() + 2),
                           Qt.AlignmentFlag.AlignCenter, text)
