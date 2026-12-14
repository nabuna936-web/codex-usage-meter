"""Aggregation and Windows preferences for Codex 用量."""
from __future__ import annotations

import json
import os
import sys
import winreg
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pricing

STORE = Path(os.environ['LOCALAPPDATA']) / 'CodexUsageMeter'
CONFIG = STORE / 'preferences.json'
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
APP_ID = 'CodexUsageMeter'
ZONE = timezone(timedelta(hours=8))


def clock():
    return datetime.now(ZONE).replace(tzinfo=None)


def launch_command():
    if getattr(sys, 'frozen', False):
        return f'"{sys.executable}"'
    return f'"{Path(sys.executable).with_name("pythonw.exe")}" "{Path(__file__).with_name("main.py")}"'


def autostart(enable=None):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0,
                        winreg.KEY_READ if enable is None else winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        if enable is True:
            winreg.SetValueEx(key, APP_ID, 0, winreg.REG_SZ, launch_command())
        if enable is False:
            try:
                winreg.DeleteValue(key, APP_ID)
            except FileNotFoundError:
                pass
        try:
            return winreg.QueryValueEx(key, APP_ID)[0] == launch_command()
        except FileNotFoundError:
            return False


def prefs():
    settings = dict(fx=pricing.DEFAULT_FX, fx_date=pricing.FX_DATE, automatic=True,
                    checked='', budget=100., period=0, alert='', pos=[], overrides={}, days=7)
    try:
        values = json.loads(CONFIG.read_text(encoding='utf-8'))
        if isinstance(values, dict):
            settings.update(values)
    except (OSError, ValueError):
        pass
    return settings


def save(p):
    STORE.mkdir(parents=True, exist_ok=True)
    temp = CONFIG.with_suffix('.tmp')
    temp.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(CONFIG)


def money(amount):
    if amount is None:
        return '—'
    if 0 < amount < 0.005:
        return '< ¥0.01'
    return f'¥{amount:,.2f}'


@dataclass
class Stats:
    tokens: int = 0
    inputs: int = 0
    cached: int = 0
    outputs: int = 0
    unpriced: int = 0
    amount: float = 0.
    missing: int = 0

    @property
    def cny(self):
        return None if self.tokens and self.unpriced == self.tokens else self.amount

    @property
    def text(self):
        return money(self.cny)

    def add(self, entry, value):
        self.tokens += entry.total
        self.inputs += entry.input
        self.cached += entry.cached
        self.outputs += entry.output
        if entry.summary:
            self.missing += entry.total
        if value is None:
            self.unpriced += entry.total
        else:
            self.amount += value


class Report:
    def __init__(self, entries, p, today=None):
        self.today = today or clock().date()
        self.entries = entries
        self.daily = defaultdict(Stats)
        self.periods = [Stats(), Stats(), Stats()]
        self.rows = [[], [], []]
        self.models = set()
        for e in entries:
            unit = pricing.usd(e, p['overrides'])
            value = None if unit is None else unit * p['fx']
            day = e.ts.date()
            periods = [2]
            if not e.summary:
                self.models.add(e.model)
                self.daily[day].add(e, value)
                if day == self.today:
                    periods.append(0)
                if (day.year, day.month) == (self.today.year, self.today.month):
                    periods.append(1)
            for i in periods:
                self.periods[i].add(e, value)
                self.rows[i].append((e, value))

    def trend(self, days):
        result = []
        for i in reversed(range(days)):
            d = self.today - timedelta(days=i)
            s = self.daily[d]
            result.append((d, s.tokens, s.cny))
        return result

    def grouped(self, period, mode, sid=None):
        groups = {}
        for e, value in self.rows[period]:
            if sid and sid != e.sid:
                continue
            if sid:
                group = e.turn or ('summary' if e.summary else e.ts.isoformat())
            elif mode == 0:
                group = e.sid
            else:
                group = e.model if not e.summary else '仅有历史总数'
            if group not in groups:
                groups[group] = [e, Stats(), set()]
            row = groups[group]
            row[0] = e
            row[1].add(e, value)
            if not e.summary:
                row[2].add(e.model)
        return sorted(groups.items(), key=(lambda item: item[1][0].ts)
                      if mode == 0 or sid else (lambda item: item[1][1].tokens), reverse=True)

