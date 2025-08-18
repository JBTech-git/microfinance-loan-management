# Manual migration to add missing column for installment_amount on EmiAgentAssign
# This addresses runtime DB error: no such column: loan_emiagentassign.installment_amount

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('loan', '0033_emiagentassign'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                'ALTER TABLE loan_emiagentassign '\
                'ADD COLUMN installment_amount NUMERIC NOT NULL DEFAULT 0.0'
            ),
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
