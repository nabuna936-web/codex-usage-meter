from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import QWidget, QScrollArea, QProgressBar, QFrame
from widgets import (box, label, rule, Segment, Row, TEAL, GREY, INK, ALIGN,
                     icon_button, fit_number, POLICY, text_button)
from trend import Trend
from meter_core import clock


class Details(QWidget):
    timespan = Signal(int)
    refresh = Signal()

    def __init__(self, p):
        super().__init__()
        self.p = p
        self.sid = None
        self.mode = 0
        self.limit = 60
        self.data = None
        layout = box('v', self, 8)
        self.notice = label('', 11, '#A55619')
        layout.addWidget(self.notice)
        self.metrics = []
        row = box(gap=9)
        for desc in ('输入 Token', '其中缓存命中', '输出 Token'):
            cell = box('v', gap=0)
            cell.addWidget(label(desc, 11, GREY))
            val = label()
            val.setFixedHeight(23)
            cell.addWidget(val)
            self.metrics.append(val)
            row.addLayout(cell, 1)
        layout.addLayout(row)
        layout.addWidget(rule())
        row = box()
        row.addWidget(label('每日 Token', 13, INK, 600))
        row.addStretch()
        self.days = Segment(['7 天', '30 天'], int(p['days'] == 30), 42)
        self.days.chosen.connect(lambda i: self.timespan.emit([7, 30][i]))
        row.addWidget(self.days)
        layout.addLayout(row)
        self.chart = Trend()
        self.chart.setFixedHeight(110)
        layout.addWidget(self.chart)
        layout.addWidget(rule())
        row = box(gap=5)
        self.back = icon_button('arrow-left', '返回对话列表', self.go_back)
        self.group_title = label('', 12, INK, 600)
        self.group_title.setSizePolicy(POLICY.Ignored, POLICY.Preferred)
        self.tabs = Segment(['对话', '模型'], 0, 44)
        self.tabs.chosen.connect(self.switch)
        row.addWidget(self.back)
        row.addWidget(self.tabs)
        row.addWidget(self.group_title, 1)
        for text, width in [('Token', 94), ('估算金额', 80)]:
            w = label(text, 11, GREY)
            w.setAlignment(ALIGN.AlignRight | ALIGN.AlignVCenter)
            w.setFixedWidth(width)
            row.addWidget(w)
        row.addSpacing(21)
        layout.addLayout(row)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setStyleSheet('background:white')
        self.scroll.setMinimumHeight(45)
        layout.addWidget(self.scroll, 1)
        layout.addWidget(rule())
        self.budget_block = QWidget()
        bl = box('v', self.budget_block, 5)
        row = box()
        self.b_title = label('本月预算', 12, GREY)
        row.addWidget(self.b_title)
        row.addStretch()
        self.b_text = label('', 13, INK, 600, True)
        row.addWidget(self.b_text)
        bl.addLayout(row)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(5)
        bl.addWidget(self.progress)
        layout.addWidget(self.budget_block)
        row = box(gap=4)
        self.status = label('', 11, GREY)
        self.status.setSizePolicy(POLICY.Ignored, POLICY.Preferred)
        self.fx = label('', 11, GREY)
        row.addWidget(self.status, 1)
        row.addWidget(self.fx)
        row.addWidget(icon_button('refresh-cw', '重新读取用量和汇率', self.refresh.emit, 14))
        layout.addLayout(row)

    def switch(self, i):
        self.mode = i
        self.go_back()

    def go_back(self):
        self.sid = None
        self.limit = 60
        self.fill_rows(True)

    def drill(self, sid):
        self.sid = sid
        self.limit = 60
        self.fill_rows(True)

    def more(self):
        self.limit += 60
        self.fill_rows()

    def fill_rows(self, reset=False):
        if self.data is None:
            return
        groups = self.data.grouped(self.p['period'], self.mode, self.sid)
        self.back.setVisible(bool(self.sid))
        self.tabs.setVisible(not self.sid)
        self.group_title.setText('')
        if self.sid and groups:
            title = groups[0][1][0].title
            self.group_title.setToolTip(title)
            self.group_title.setText(self.group_title.fontMetrics().elidedText(
                title, Qt.TextElideMode.ElideRight, 139))
        offset = 0 if reset else self.scroll.verticalScrollBar().value()
        pane = QWidget()
        pane.setObjectName('rowlist')
        pane.setStyleSheet('QWidget#rowlist{background:white;}')
        items = box('v', pane)
        for i, (key, (e, stats, models)) in enumerate(groups[:self.limit]):
            models = ' / '.join(sorted(models)) or '只有历史总数'
            if self.sid:
                name = f'第 {len(groups)-i} 轮 · {e.ts:%m/%d %H:%M}' if not e.summary else '历史汇总'
                sub = models
            elif self.mode == 1:
                name = key
                sub = f'入 {stats.inputs:,}  ·  出 {stats.outputs:,}' if not stats.missing else '缺少日期和模型明细'
            else:
                name = e.title
                sub = (f'{e.ts:%m/%d}  ·  ' if not e.summary else '') + models
            record = Row(key, name, sub, stats, self.mode == 0 and not self.sid)
            record.selected.connect(self.drill)
            items.addWidget(record)
        if len(groups) > self.limit:
            items.addWidget(text_button('加载更多', self.more))
        if not groups:
            empty = label('这个时段还没有用量记录', 12, GREY)
            empty.setAlignment(ALIGN.AlignCenter)
            items.addWidget(empty, 1)
        items.addStretch()
        old = self.scroll.takeWidget()
        if old is not None:
            old.deleteLater()
        self.scroll.setWidget(pane)
        self.scroll.verticalScrollBar().setValue(offset)
        if offset:
            QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(offset))

    def render(self, data):
        self.data = data
        period = self.p['period']
        stats = data.periods[period]
        self.notice.setVisible(bool(stats.unpriced))
        self.notice.setText(f'{stats.unpriced:,} Token 缺少明细或单价，未计入金额。')
        for w, n in zip(self.metrics, [stats.inputs, stats.cached, stats.outputs]):
            fit_number(w, f'{n:,}' if stats.tokens != stats.missing or not stats.tokens else '—', 125, 16)
        self.chart.set_data(data.trend(self.p['days']))
        self.fill_rows()
        budget = self.p['budget']
        self.budget_block.setVisible(budget > 0)
        if budget > 0:
            month = data.periods[1]
            ratio = month.amount / budget
            self.b_title.setText('本月已达预算' if ratio >= 1 else '本月预算')
            self.b_text.setText(f'{month.text}  /  ¥{budget:,.2f}')
            color = '#C16A24' if ratio >= 1 else TEAL
            self.progress.setStyleSheet('QProgressBar{background:#E8EFEC;border:0;border-radius:2px;}'
                                        'QProgressBar::chunk{background:'+color+';border-radius:2px;}')
            self.progress.setValue(min(1000, int(ratio * 1000)))
        self.fx.setText(f'1 USD ≈ ¥{self.p["fx"]:g}')
        self.fx.setToolTip(f'Frankfurter  ·  {self.p["fx_date"]}' if self.p['automatic'] else '手动汇率')

