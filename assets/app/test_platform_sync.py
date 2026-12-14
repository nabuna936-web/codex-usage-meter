from decimal import Decimal
import unittest
from platform_sync import parse_dashboard


class PlatformTests(unittest.TestCase):
    def sample(self, total='12.34', balance='87.66'):
        return f'近 24 小时消耗\n¥1.23\n历史使用情况\n¥{total}\n总消耗 (CNY)\n请求计数\n42\n剩余额度\n正常\n¥{balance}'

    def test_reads_labelled_platform_numbers(self):
        s = parse_dashboard(self.sample(), now=100)
        self.assertEqual((s.total, s.last24, s.balance, s.requests),
                         (Decimal('12.34'), Decimal('1.23'), Decimal('87.66'), 42))
        self.assertFalse(s.stale(220)); self.assertTrue(s.stale(221))

    def test_comma_and_zero_balance(self):
        s = parse_dashboard(self.sample('1,234.56', '0').replace('正常', '余额已耗尽'))
        self.assertEqual(s.total, Decimal('1234.56')); self.assertEqual(s.balance, 0)

    def test_no_inference_for_missing_or_foreign_fields(self):
        for text in [self.sample().replace('历史使用情况', 'Unknown'),
                     self.sample().replace('¥', '$'), '请登录 ¥87.66',
                     self.sample().replace('请求计数', 'unknown')]:
            with self.assertRaises(ValueError): parse_dashboard(text)


if __name__ == '__main__': unittest.main()
