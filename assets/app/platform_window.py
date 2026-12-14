"""Dedicated user-operated browser. Credentials stay inside its local profile."""
from urllib.parse import urlsplit
from PySide6.QtCore import QTimer, QUrl, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from platform_sync import DASHBOARD, parse_dashboard


class PlatformWindow(QWidget):
    updated = Signal(object)
    problem = Signal(str)
    bound = Signal(bool)

    def __init__(self, store, enabled=False):
        super().__init__()
        self.setWindowTitle('绑定 CCTQ 账单 · 请核对当前账号')
        self.resize(1080, 780)
        self.enabled = enabled
        self.loaded = False
        self.pending_bind = False
        self.pending_read = False
        layout = QVBoxLayout(self)
        self.note = QLabel('请登录实际消费的账号，核对金额后点击确认绑定。只读取网页显示的金额，不读取密码或 API Key。')
        self.note.setWordWrap(True)
        self.note.setMaximumHeight(60)
        layout.addWidget(self.note)
        row = QHBoxLayout()
        confirm = QPushButton('确认绑定当前账号')
        confirm.clicked.connect(self.confirm)
        refresh = QPushButton('重新加载概览')
        refresh.clicked.connect(lambda: self.view.setUrl(QUrl(DASHBOARD)))
        row.addWidget(confirm); row.addWidget(refresh); row.addStretch()
        layout.addLayout(row)
        self.profile = QWebEngineProfile('cctq-billing', self)
        self.profile.setPersistentStoragePath(str(store / 'cctq-browser'))
        self.profile.setCachePath(str(store / 'cctq-browser-cache'))
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.view = QWebEngineView(self)
        self.page = QWebEnginePage(self.profile, self.view)
        self.view.setPage(self.page)
        layout.addWidget(self.view, 1)
        self.view.loadStarted.connect(self.loading)
        self.view.loadFinished.connect(self.finished)
        self.refresh = QTimer(self)
        self.refresh.setInterval(60000)
        self.refresh.timeout.connect(self.reload_bound)
        self.refresh.start()
        self.view.setUrl(QUrl(DASHBOARD))

    def open(self):
        # A user may switch accounts here; require confirmation again.
        if self.enabled:
            self.disconnect()
        self.show(); self.raise_(); self.activateWindow()

    def loading(self):
        self.loaded = False

    def finished(self, ok):
        self.loaded = ok
        if self.enabled and not self.isVisible():
            if ok:
                QTimer.singleShot(4000, self.read)
            else:
                self.problem.emit('CCTQ 网页加载失败，保留上次读数')

    def reload_bound(self):
        # Never interrupt a visible login form or an account-switch operation.
        if self.enabled and not self.isVisible():
            self.view.setUrl(QUrl(DASHBOARD))

    def confirm(self):
        self.pending_bind = True
        self.read()

    def read(self):
        url = urlsplit(self.view.url().toString())
        if not self.loaded or url.scheme != 'https' or url.hostname != 'www.cctq.ai' or url.path != '/dashboard/overview':
            self.pending_bind = False
            self.note.setText('请先登录并打开概览，再核对金额后绑定。')
            self.problem.emit('CCTQ 需登录或打开概览，未获得新账单')
            return
        if self.pending_read:
            return
        self.pending_read = True
        self.page.runJavaScript('document.body.innerText', self.receive)

    def receive(self, text):
        self.pending_read = False
        try:
            snapshot = parse_dashboard(text or '')
        except ValueError as exc:
            self.pending_bind = False
            self.note.setText(str(exc))
            self.problem.emit(str(exc))
            return
        if self.pending_bind:
            self.pending_bind = False
            self.enabled = True
            self.bound.emit(True)
        if self.enabled:
            self.updated.emit(snapshot)
            self.note.setText(f'已读取：累计 ¥{snapshot.total}，近24小时 ¥{snapshot.last24}，余额 ¥{snapshot.balance}。网页统计可能有延迟。')

    def disconnect(self):
        self.enabled = False
        self.pending_bind = False
        self.bound.emit(False)
        self.note.setText('已停止同步。网站登录信息仍留在本机专用浏览器，可打开网站退出登录。')

    def closeEvent(self, event):
        event.ignore()
        self.hide()
