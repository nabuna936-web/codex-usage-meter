"""Read CCTQ's displayed CNY amounts; never infer account bills from tokens."""
from dataclasses import dataclass
from decimal import Decimal
import re
import time

ORIGIN = 'https://www.cctq.ai'
DASHBOARD = ORIGIN + '/dashboard/overview'


@dataclass(frozen=True)
class Snapshot:
    total: Decimal
    last24: Decimal
    balance: Decimal
    requests: int
    captured: float

    def stale(self, now=None):
        return (time.time() if now is None else now) - self.captured > 120


def parse_dashboard(text, now=None):
    """Parse only explicitly labelled currency fields, not incidental numbers."""
    def amount(label):
        match = re.search(label + r'\s*(?:余额已耗尽|正常)?\s*[¥￥]\s*([0-9][0-9,]*(?:\.[0-9]+)?)', text)
        if not match:
            raise ValueError('未找到平台人民币字段，请确认登录账号与概览页面')
        return Decimal(match.group(1).replace(',', ''))
    count = re.search(r'请求计数\s*([0-9][0-9,]*)', text)
    if count is None:
        raise ValueError('平台请求统计尚未加载')
    return Snapshot(amount('历史使用情况'), amount('近\s*24\s*小时消耗'),
                    amount('剩余额度'), int(count.group(1).replace(',', '')),
                    time.time() if now is None else now)
