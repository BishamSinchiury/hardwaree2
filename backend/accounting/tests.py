from django.test import TestCase
from accounting.services import AccountingService
from accounting.models import ChartOfAccount, JournalEntry
from accounts.models import User as AccountUser
from decimal import Decimal

class AccountingTests(TestCase):
    def setUp(self):
        self.cash = ChartOfAccount.objects.create(code='1001', name='Cash', type='ASSET')
        self.sales = ChartOfAccount.objects.create(code='4000', name='Sales', type='INCOME')
        self.user = AccountUser.objects.create_superuser(username='admin', password='password', full_name="Admin")

    def test_create_balanced_entry(self):
        lines = [
            {'account_code': '1001', 'debit': 1000, 'credit': 0},
            {'account_code': '4000', 'debit': 0, 'credit': 1000}
        ]
        je = AccountingService.create_journal_entry("Test Sale", "MANUAL", 1, lines, self.user)
        self.assertIsNotNone(je.id)
        self.assertEqual(je.lines.count(), 2)

    def test_unbalanced_entry_fails(self):
        lines = [
            {'account_code': '1001', 'debit': 1000, 'credit': 0},
            {'account_code': '4000', 'debit': 0, 'credit': 900} # 100 difference
        ]
        with self.assertRaises(Exception):
            AccountingService.create_journal_entry("Bad Sale", "MANUAL", 1, lines, self.user)
