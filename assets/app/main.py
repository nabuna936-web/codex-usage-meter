"""Codex 用量悬浮窗. Run with Python 3.11 + PySide6 Essentials on Windows."""
from __future__ import annotations

import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import (Qt, QTimer, QPoint, QRectF, QStandardPaths, QLockFile,
                           QEvent, QSize)
from PySide6.QtGui import QIcon, QPainter, QColor, QPen, QAction, QCursor
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QSystemTrayIcon, QLayout, QFrame,
                               QStackedWidget, QPushButton)

from details import Details
from options import Options
from widgets import (box, icon_button, pix, fit_number, rule, label, brand, Segment,
                     ALIGN, POLICY, STYLE, INK, GREY, TEAL)
from usage import Collector
from meter_core import STORE, Report, clock, save, prefs, autostart
import pricing

NAME = 'Codex 用量'
SOCKET = 'CodexUsageMeter.V1'
FLAGS = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.NoDropShadowWindowHint)


class Meter(QWidget):
    def __init__(self, test=False):
        super().__init__(None, FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle(NAME)
        self.setWindowIcon(QIcon(brand(128)))
        self.test = test
        self.p = prefs()
        self.mode = 'small'
        self.previous = self.mode
        self.dragging = None
        self.anchor = self.p['pos']
        self.reader = Collector()
        self.worker = ThreadPoolExecutor(2, thread_name_prefix='meter')
        self.pending = self.rate_job = None
        self.next_rate = 0
        self.fxerr = ''
        self.problem = ''
        self.report = Report([], self.p)
        self.synced = None
        self.entries = []
        self.platform_window = None
        self.platform_snapshot = None
        self.platform_error = ''
        self.make_ui()
        self.make_tray()
        self.display('small')
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.tick = QTimer(self)
        self.tick.timeout.connect(self.scan)
        if not test:
            self.tick.start(4000)
            self.scan()
            if self.p.get('platform_enabled'):
                self.bind_platform(show=False)

    def make_ui(self):
        self.setStyleSheet(STYLE)
        root = box('v', self, 9, (22, 16, 22, 16))
        root.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        header = box(gap=4)
        brandmark = label()
        icon = brand(66)
        icon.setDevicePixelRatio(3)
        brandmark.setPixmap(icon)
        brandmark.setToolTip('Codex 用量')
        header.addWidget(brandmark)
        self.title = label('Codex', 14, INK, 600, True)
        header.addWidget(self.title)
        header.addStretch()
        self.period = Segment(['今日', '本月', '累计'], self.p['period'], 40)
        self.period.chosen.connect(self.choose)
        header.addWidget(self.period)
        header.addSpacing(1)
        self.settings_button = icon_button('settings', '用量设置', self.settings)
        self.fold = icon_button('chevron-down', '展开明细', self.toggle, 18)
        self.hide_button = icon_button('minus', '隐藏到系统托盘', self.hide_or_exit)
        header.addWidget(self.settings_button)
        header.addWidget(self.hide_button)
        header.addWidget(self.fold)
        root.addLayout(header)

        self.summary = QWidget()
        self.summary.setFixedHeight(51)
        summary = box('h', self.summary, 13)
        self.numbers = []
        self.captions = []
        for i, text in enumerate(['Token 用量', 'API 估算']):
            if i:
                div = rule(True)
                div.setFixedHeight(34)
                summary.addWidget(div)
            section = box('v', gap=0)
            cap = label(text, 11, GREY)
            self.captions.append(cap)
            section.addWidget(cap)
            n = label('…', 23, INK, 600, True)
            n.setMinimumWidth(0)
            n.setSizePolicy(POLICY.Ignored, POLICY.Preferred)
            n.setFixedHeight(32)
            self.numbers.append(n)
            section.addWidget(n)
            summary.addLayout(section, 54 if i == 0 else 46)
        root.addWidget(self.summary)
        self.platform_note = label('费用为本机估算，非平台扣款；可在设置中绑定 CCTQ。', 10, GREY)
        self.platform_note.setWordWrap(True)
        root.addWidget(self.platform_note)
        self.stack = QStackedWidget()
        self.details = Details(self.p)
        self.details.timespan.connect(self.span)
        self.details.refresh.connect(self.force_refresh)
        self.options = Options()
        self.options.saved.connect(self.apply_settings)
        self.options.cancel.connect(self.cancel_settings)
        self.options.bind_platform.connect(self.bind_platform)
        self.options.unbind_platform.connect(self.unbind_platform)
        self.stack.addWidget(self.details)
        self.stack.addWidget(self.options)
        root.addWidget(self.stack, 1)

    def make_tray(self):
        self.menu = QMenu(self)
        self.menu.addAction('显示悬浮窗', self.reveal)
        self.menu.addAction('查看用量明细', lambda: self.reveal('detail'))
        self.menu.addAction('设置', self.settings)
        self.menu.addSeparator()
        self.menu.addAction('隐藏悬浮窗', self.hide_or_exit)
        self.menu.addAction('退出', QApplication.quit)
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setContextMenu(self.menu)
        self.tray.setToolTip(NAME)
        self.tray.activated.connect(self.tray_click)
        self.tray.messageClicked.connect(lambda: self.reveal('detail'))
        if not self.test:
            self.tray.show()

    def tray_click(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.reveal()

    def hide_or_exit(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
        else:
            QApplication.quit()

    def closeEvent(self, event):
        event.ignore()
        self.hide_or_exit()

    def reveal(self, mode=None):
        if mode in ('detail', 'small'):
            self.display(mode)
        self.show()
        self.raise_()
        self.activateWindow()

    def settings(self):
        if self.mode == 'options':
            self.cancel_settings()
            return
        self.previous = self.mode
        self.options.load(self.p, self.report.models)
        self.display('options')
        self.reveal()

    def apply_settings(self):
        if self.options.write(self.p):
            self.persist()
            self.rebuild()
            self.display(self.previous)
            self.scan()

    def cancel_settings(self):
        self.display(self.previous)

    def toggle(self):
        if self.mode == 'options':
            self.cancel_settings()
        else:
            self.display('detail' if self.mode == 'small' else 'small')

    def display(self, mode):
        self.mode = mode
        small, settings = mode == 'small', mode == 'options'
        self.stack.setVisible(not small)
        self.stack.setCurrentWidget(self.options if settings else self.details)
        self.summary.setVisible(not settings)
        self.settings_button.setVisible(not settings)
        self.period.setVisible(not settings)
        self.hide_button.setVisible(not settings)
        self.title.setText('Codex' if small else 'Codex 用量' if not settings else '用量设置')
        self.title.setStyleSheet('font-family:"Segoe UI","Microsoft YaHei UI";font-weight:600;font-size:14px;')
        self.fold.setIcon(QIcon(pix('x' if settings else 'chevron-down' if small else 'chevron-up', GREY, 18)))
        self.fold.setToolTip('关闭设置' if settings else '展开明细' if small else '收起明细')
        self.fold.setAccessibleName(self.fold.toolTip())
        area = self.area()
        width = 344 if small else 462
        height = 158 if small else min(668 if not settings else 639, area.height())
        self.setFixedSize(width, height)
        if not self.anchor:
            self.anchor = [area.right()-14, area.top()+62]
        self.position()
        self.render()

    def area(self):
        screen = None
        if self.anchor:
            screen = QApplication.screenAt(QPoint(*self.anchor))
        return (screen or QApplication.primaryScreen()).availableGeometry()

    def position(self):
        area = self.area()
        x = max(area.left(), min(self.anchor[0]-self.width(), area.right()+1-self.width()))
        y = max(area.top(), min(self.anchor[1], area.bottom()+1-self.height()))
        self.move(x, y)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(7, 6, -7, -8)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range(6, 0, -1):
            p.setBrush(QColor(13, 43, 35, 2+(6-i)*2))
            p.drawRoundedRect(rect.adjusted(-i, -i+1, i, i+1), 9+i, 9+i)
        p.setPen(QPen(QColor('#CDDCD6'), 1))
        p.setBrush(QColor('#FFFFFF'))
        p.drawRoundedRect(rect, 9, 9)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and (event.position().y() <= 54 or self.mode == 'small'):
            self.dragging = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self.dragging is not None:
            self.move(event.globalPosition().toPoint() - self.dragging)

    def mouseReleaseEvent(self, event):
        if self.dragging is not None:
            self.dragging = None
            self.anchor = [self.x() + self.width() - 1, self.y()]
            self.position()
            self.anchor = [self.x() + self.width(), self.y()]
            self.p['pos'] = self.anchor
            self.persist()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.mode != 'options':
            self.dragging = None
            self.toggle()

    def contextMenuEvent(self, event):
        self.menu.popup(event.globalPos())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.mode == 'small':
                self.hide_or_exit()
            else:
                self.toggle()
        else:
            super().keyPressEvent(event)

    def persist(self):
        if not self.test:
            try:
                save(self.p)
            except OSError:
                self.problem = '无法保存偏好设置'

    def choose(self, i):
        self.p['period'] = i
        self.details.sid = None
        self.details.limit = 60
        self.persist()
        self.render()
        self.details.scroll.verticalScrollBar().setValue(0)

    def span(self, days):
        self.p['days'] = days
        self.persist()
        self.details.chart.set_data(self.report.trend(days))

    def render(self):
        s = self.report.periods[self.p['period']]
        small = self.mode == 'small'
        loading = self.synced is None and not self.problem
        unpriced = bool(s.unpriced)
        over = self.p['budget'] and self.report.periods[1].amount >= self.p['budget']
        self.captions[0].setText('Token 用量' if not self.problem else '用量 · 读取异常')
        self.captions[0].setToolTip(self.problem or '本机 Codex 记录，按北京时间统计')
        self.captions[1].setText(('部分估算' if unpriced else 'API 估算') + (' · 月预算已达' if over else ' · 人民币'))
        tip = '按当前 API 单价与美元汇率换算，非实际账单。'
        if unpriced:
            tip += f'\n有 {s.unpriced:,} Token 缺少明细或价格，未计费。'
        self.captions[1].setToolTip(tip)
        self.numbers[1].setToolTip(tip + (f'\n¥{s.cny:,.5f}' if s.cny is not None else ''))
        self.numbers[0].setToolTip(f'输入 {s.inputs:,}（含缓存 {s.cached:,}）\n输出 {s.outputs:,}'
                                   + (f'\n只有总量 {s.missing:,}' if s.missing else ''))
        fit_number(self.numbers[0], '…' if loading else f'{s.tokens:,}', 145 if small else 206, 23 if small else 27)
        fit_number(self.numbers[1], '…' if loading else s.text, 122 if small else 175,
                   23 if small else 27, '#B0571B' if over else TEAL)
        snapshot = self.platform_snapshot
        if self.p.get('platform_enabled'):
            stale = snapshot is not None and (snapshot.stale() or bool(self.platform_error))
            self.captions[1].setText('CCTQ 累计' + (' · 旧读数' if stale else ' · 网页'))
            fit_number(self.numbers[1], f'¥{snapshot.total:,.2f}' if snapshot else '待同步',
                       122 if small else 175, 23 if small else 27, '#B0571B' if stale else TEAL)
            if snapshot:
                stamp = time.strftime('%H:%M:%S', time.localtime(snapshot.captured))
                note = f'平台24h ¥{snapshot.last24:,.2f} · 余额 ¥{snapshot.balance:,.2f} · {stamp}'
            else:
                note = 'CCTQ 等待登录或首次同步，不以本机估算代替账单'
            if self.platform_error:
                note += ' · ' + self.platform_error
            elif stale:
                note += ' · 超过2分钟未同步'
            self.platform_note.setText(note)
            tip = '来自 CCTQ 已登录网页，整个账号累计消费，不随本机日期筛选。\n网页自身可能延迟；不是单次对话费用。'
            self.captions[1].setToolTip(tip)
            self.numbers[1].setToolTip(tip)
        else:
            self.platform_note.setText(self.platform_error or '费用为本机估算，非平台扣款；可在设置中绑定 CCTQ。')
        if self.mode == 'detail':
            self.details.render(self.report)
            self.status()
        today = self.report.periods[0]
        self.tray.setToolTip(f'{NAME}  ·  今日 {today.tokens:,} Token  ·  估算 {today.text}')

    def status(self):
        msg = self.problem or self.fxerr
        self.details.status.setText(msg if msg else
                                    (f'本机记录  ·  更新于 {self.synced:%H:%M:%S}' if self.synced else '正在读取…'))
        self.details.status.setToolTip(msg or '北京时间  ·  按本机 Codex 日志增量更新')

    def rebuild(self):
        self.report = Report(self.entries, self.p)
        self.render()
        budget = self.p['budget']
        month = self.report.periods[1]
        key = self.report.today.strftime('%Y-%m') + f':{budget}'
        if budget and month.amount >= budget and self.p['alert'] != key and not self.test:
            self.tray.showMessage('Codex 月预算提醒',
                                  f'本月 API 估算已达 {month.text}，预算为 ¥{budget:,.2f}。')
            self.p['alert'] = key
            self.persist()

    def force_refresh(self):
        self.p['checked'] = ''
        self.next_rate = 0
        self.details.status.setText('正在更新…')
        self.scan()

    def scan(self):
        if self.p.get('platform_enabled'):
            self.render()
        if self.pending is None:
            self.pending = self.worker.submit(self.reader.scan)
        if self.rate_job is None and self.p['automatic'] and self.p['checked'] != clock().date().isoformat():
            if time.monotonic() >= self.next_rate:
                self.rate_job = self.worker.submit(pricing.fetch_rate)
        if not self.timer.isActive():
            self.timer.start(150)

    def poll(self):
        changed = False
        if self.pending is not None and self.pending.done():
            try:
                entries = self.pending.result()
                changed = (entries != self.entries or not self.synced or self.report.today != clock().date()
                           or self.problem != next(iter(self.reader.errors), ''))
                self.entries = entries
                self.problem = next(iter(self.reader.errors), '')
                self.synced = clock()
            except Exception:
                self.problem = '暂时无法读取用量，稍后重试'
                changed = True
            self.pending = None
        if self.rate_job is not None and self.rate_job.done():
            if self.p['automatic']:
                try:
                    self.p['fx'], self.p['fx_date'] = self.rate_job.result()
                    self.p['checked'] = clock().date().isoformat()
                    self.persist()
                    self.fxerr = ''
                    changed = True
                except Exception:
                    self.next_rate = time.monotonic() + 3600
                    self.fxerr = '汇率更新失败，沿用上次汇率'
            self.rate_job = None
        if changed:
            self.rebuild()
        self.status()
        if self.pending is None and self.rate_job is None:
            self.timer.stop()

    def shutdown(self):
        self.tick.stop()
        self.timer.stop()
        self.tray.hide()
        self.worker.shutdown(wait=False, cancel_futures=True)

    def bind_platform(self, show=True):
        if self.platform_window is None:
            try:
                from platform_window import PlatformWindow
                self.platform_window = PlatformWindow(STORE, self.p.get('platform_enabled', False))
                self.platform_window.updated.connect(self.platform_updated)
                self.platform_window.problem.connect(self.platform_failed)
                self.platform_window.bound.connect(self.platform_bound)
            except ImportError:
                self.platform_error = '网页组件未安装，需安装 PySide6-Addons'
                self.render()
                return
        if show:
            self.platform_window.open()

    def unbind_platform(self):
        if self.platform_window:
            self.platform_window.disconnect()
        else:
            self.platform_bound(False)

    def platform_updated(self, snapshot):
        self.platform_snapshot = snapshot
        self.platform_error = ''
        self.render()

    def platform_failed(self, message):
        self.platform_error = message
        self.render()

    def platform_bound(self, enabled):
        self.p['platform_enabled'] = enabled
        if not enabled:
            self.platform_snapshot = None
            self.platform_error = ''
        self.persist()
        self.render()


def run():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(NAME)
    STORE.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(STORE / 'meter.lock'))
    if not lock.tryLock(200):
        s = QLocalSocket()
        s.connectToServer(SOCKET)
        s.waitForConnected(1000)
        s.disconnectFromServer()
        return 0
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    server.listen(SOCKET)
    win = Meter()
    if '--bind-cctq' in sys.argv:
        QTimer.singleShot(500, win.bind_platform)
    def raise_existing():
        while server.hasPendingConnections():
            connection = server.nextPendingConnection()
            connection.close()
            connection.deleteLater()
        win.reveal()
    server.newConnection.connect(raise_existing)
    app.aboutToQuit.connect(win.shutdown)
    win.show()
    result = app.exec()
    server.close()
    lock.unlock()
    return result


if __name__ == '__main__':
    sys.exit(run())
