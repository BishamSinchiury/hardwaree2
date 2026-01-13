from django.db import transaction
from .models import JournalEntry, JournalLine, ChartOfAccount, FiscalYear
from datetime import datetime

class AccountingService:
    @staticmethod
    def create_journal_entry(description, reference_type, reference_id, lines, user=None, date=None):
        """
        Creates a balanced journal entry.
        lines: list of dicts {'account_code': str, 'debit': decimal, 'credit': decimal}
        """
        if not date:
            date = datetime.now().date()

        # Validate balance
        total_debit = sum(line.get('debit', 0) for line in lines)
        total_credit = sum(line.get('credit', 0) for line in lines)
        
        if total_debit != total_credit:
            raise Exception(f"Journal Entry Unbalanced: Debit {total_debit} != Credit {total_credit}")

        with transaction.atomic():
            je = JournalEntry.objects.create(
                description=description,
                reference_type=reference_type,
                reference_id=reference_id,
                created_by=user,
                # transaction_date defaults to now in model, but we might want to override if date passed
            )
            # If date is not auto-add field or we want to override
            # je.transaction_date = date 
            # je.save()

            for line in lines:
                account = ChartOfAccount.objects.get(code=line['account_code'])
                JournalLine.objects.create(
                    journal=je,
                    account=account,
                    debit=line.get('debit', 0),
                    credit=line.get('credit', 0)
                )
            
            return je

    @staticmethod
    def get_account_balance(account_code):
        # Todo: Calculate balance based on account type (Asset/Exp = Debit normal, Liab/Eq/Inc = Credit normal)
        pass
