from PySide6.QtCore import QUrl, Signal, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QAbstractSpinBox,
                               QWidget, QScrollArea)
from widgets import box, label, text_button, rule, icon_button, GREY, TEAL, INK
from meter_core import autostart
import pricing


class Field(QDoubleSpinBox):
    def __init__(self, decimals=2, minimum=0, maximum=9999999.99):
        super().__init__()
        self.setDecimals(decimals)
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.setRange(minimum, maximum)
        self.setFixedHeight(33)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def wheelEvent(self, event):
        event.ignore()


class Options(QWidget):
    saved = Signal()
    cancel = Signal()

    def __init__(self):
        super().__init__()
        outer = box('v', self, 10)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll, 1)
        body = QWidget()
        body.setStyleSheet('QWidget#settingsBody {background:white;}')
        body.setObjectName('settingsBody')
        scroll.setWidget(body)
        self.scroll = scroll
        pane = box('v', body, 10, (0, 3, 6, 3))
        pane.addWidget(label('用量提醒', 14, INK, 600))
        row = box(gap=10)
        self.notify = QCheckBox('月预算提醒')
        self.budget = Field(2, .01)
        self.budget.setPrefix('¥  ')
        self.budget.setFixedWidth(145)
        self.notify.toggled.connect(self.budget.setEnabled)
        row.addWidget(self.notify)
        row.addStretch()
        row.addWidget(self.budget)
        pane.addLayout(row)
        pane.addWidget(label('按本月可计价的 API 估算金额提醒，每月一次。', 11, GREY))
        pane.addWidget(rule())
        pane.addWidget(label('人民币汇率', 14, INK, 600))
        self.auto = QCheckBox('每天自动更新汇率')
        self.fx = Field(5, .00001, 9999)
        self.fx.setFixedWidth(145)
        self.fx.setPrefix('1 USD =  ¥ ')
        row = box()
        row.addWidget(self.auto)
        row.addStretch()
        row.addWidget(self.fx)
        self.auto.toggled.connect(self.fx.setDisabled)
        pane.addLayout(row)
        self.fxnote = label('', 11, GREY)
        pane.addWidget(self.fxnote)
        pane.addWidget(rule())
        row = box(gap=5)
        row.addWidget(label('模型单价', 14, INK, 600))
        row.addWidget(label('美元 / 百万 Token', 11, GREY))
        row.addStretch()
        row.addWidget(text_button('官方价格 ↗', lambda: QDesktopServices.openUrl(QUrl(pricing.PRICE_URL))))
        pane.addLayout(row)
        row = box(gap=6)
        self.models = QComboBox()
        row.addWidget(self.models, 1)
        row.addWidget(text_button('恢复默认', self.restore))
        pane.addLayout(row)
        row = box(gap=10)
        self.prices = []
        for title in ('普通输入', '缓存命中', '输出'):
            cell = box('v', gap=5)
            cell.addWidget(label(title, 12, GREY))
            f = Field(5, 0, 100000)
            f.setAccessibleName(title)
            f.setMinimumWidth(74)
            cell.addWidget(f)
            row.addLayout(cell, 1)
            self.prices.append(f)
            f.valueChanged.connect(self.edited)
        pane.addLayout(row)
        self.models.currentTextChanged.connect(self.load_model)
        self.price_note = label('', 11, GREY)
        pane.addWidget(self.price_note)
        pane.addWidget(rule())
        self.start = QCheckBox('登录 Windows 后自动运行')
        pane.addWidget(self.start)
        pane.addWidget(label('仅统计本机 Codex 记录。金额按当前单价与汇率估算，非账单。', 11, GREY))
        links = box(gap=5)
        links.addWidget(text_button('关注作者 ↗', lambda: QDesktopServices.openUrl(QUrl('https://github.com/nabuna936-web'))))
        links.addWidget(text_button('定制服务 ↗', lambda: QDesktopServices.openUrl(QUrl('https://github.com/nabuna936-web/codex-usage-meter/issues/new?template=custom-service.yml'))))
        links.addStretch()
        pane.addLayout(links)
        pane.addWidget(label('MIT 免费开源  ·  欢迎关注支持，使用无需关注。', 11, GREY))
        pane.addStretch()
        bottom = box(gap=8)
        self.warning = label('', 11, '#A05121')
        bottom.addWidget(self.warning, 1)
        bottom.addWidget(text_button('取消', self.cancel.emit))
        bottom.addWidget(text_button('保存设置', self.saved.emit, True))
        outer.addLayout(bottom)

    def load(self, p, seen):
        self.warning.clear()
        self.overrides = dict(p['overrides'])
        self.start.setChecked(autostart())
        self.notify.setChecked(p['budget'] > 0)
        self.budget.setValue(p['budget'] or 100)
        self.budget.setEnabled(self.notify.isChecked())
        self.auto.setChecked(p['automatic'])
        self.fx.setValue(p['fx'])
        self.fx.setDisabled(p['automatic'])
        self.fxnote.setText('Frankfurter  ·  ' + p['fx_date'] if p['automatic'] else '当前使用手动汇率')
        self.models.blockSignals(True)
        self.models.clear()
        preferred = sorted(set(seen) - {'未标明'}, reverse=True)
        self.models.addItems(preferred + sorted((set(pricing.RATES) | set(self.overrides)) - set(preferred)))
        self.models.blockSignals(False)
        self.load_model(self.models.currentText())
        self.scroll.verticalScrollBar().setValue(0)

    def edited(self):
        key = self.models.currentText()
        self.overrides[key] = [field.value() for field in self.prices]
        self.price_note.setText('已自定义此模型单价，保存后将重新估算。')

    def load_model(self, key):
        standard = pricing.RATES.get(key)
        for field, rate in zip(self.prices, self.overrides.get(key, standard or (0, 0, 0))):
            field.blockSignals(True)
            field.setValue(rate)
            field.blockSignals(False)
        self.price_note.setText('使用自定义单价' if key in self.overrides else
                                '标准 API 价格  ·  ' + pricing.PRICE_DATE if standard else
                                '缺少公开单价，填写后可计价。')

    def restore(self):
        key = self.models.currentText()
        self.overrides.pop(key, None)
        self.load_model(key)

    def write(self, p):
        try:
            if self.start.isChecked() != autostart():
                autostart(self.start.isChecked())
        except OSError:
            self.warning.setText('无法更改 Windows 启动项')
            return False
        p['overrides'] = self.overrides
        p['budget'] = self.budget.value() if self.notify.isChecked() else 0
        if not self.auto.isChecked():
            p['fx'] = self.fx.value()
        if not p['automatic'] and self.auto.isChecked():
            p['checked'] = ''
            p['fx_date'] = pricing.FX_DATE
            p['fx'] = pricing.DEFAULT_FX
        p['automatic'] = self.auto.isChecked()
        return True
