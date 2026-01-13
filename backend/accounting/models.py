from django.db import models
from django.conf import settings

class FiscalYear(models.Model):
    name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=False)

    class Meta:
        managed = True
        db_table = '"accounts"."fiscal_years"'

    def __str__(self):
        return self.name

class ChartOfAccount(models.Model):
    TYPE_CHOICES = [
        ('ASSET', 'Asset'),
        ('LIABILITY', 'Liability'),
        ('EQUITY', 'Equity'),
        ('INCOME', 'Income'),
        ('EXPENSE', 'Expense'),
    ]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        managed = True
        db_table = '"accounts"."chart_of_accounts"'
        verbose_name_plural = "Chart of Accounts"

    def __str__(self):
        return f"{self.code} - {self.name}"

class JournalEntry(models.Model):
    transaction_date = models.DateField(auto_now_add=True)
    description = models.TextField(blank=True, null=True)
    reference_type = models.CharField(max_length=50, blank=True, null=True)
    reference_id = models.BigIntegerField(blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, db_column='created_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = '"accounts"."journal_entries"'
        verbose_name_plural = "Journal Entries"

    def __str__(self):
        return f"JE #{self.id} - {self.transaction_date}"

class JournalLine(models.Model):
    journal = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines', db_column='journal_id')
    account = models.ForeignKey(ChartOfAccount, on_delete=models.CASCADE, db_column='account_id')
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        managed = True
        db_table = '"accounts"."journal_lines"'

    def __str__(self):
        return f"{self.account.name} (Dr:{self.debit} Cr:{self.credit})"
