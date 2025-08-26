# Manual migration to add missing column for installment_amount on EmiAgentAssign
# This addresses runtime DB error when older DBs are missing the column, while
# avoiding duplicate-column errors on fresh databases where 0033 already creates it.

from django.db import migrations


def add_installment_amount_if_missing(apps, schema_editor):
    # Check existing columns on the table in a backend-agnostic way where possible.
    # For SQLite we use PRAGMA; for others we fall back to introspection.
    connection = schema_editor.connection
    column_exists = False

    vendor = connection.vendor
    with connection.cursor() as cursor:
        if vendor == 'sqlite':
            cursor.execute("PRAGMA table_info('loan_emiagentassign')")
            columns = [row[1] for row in cursor.fetchall()]  # row[1] = column name
            column_exists = 'installment_amount' in columns
        else:
            # Generic fallback using Django introspection
            introspection = connection.introspection
            table_description = introspection.get_table_description(cursor, 'loan_emiagentassign')
            columns = [col.name for col in table_description]
            column_exists = 'installment_amount' in columns

    if not column_exists:
        schema_editor.execute(
            "ALTER TABLE loan_emiagentassign ADD COLUMN installment_amount NUMERIC NOT NULL DEFAULT 0.0"
        )


class Migration(migrations.Migration):

    dependencies = [
        ('loan', '0033_emiagentassign'),
    ]

    operations = [
        migrations.RunPython(add_installment_amount_if_missing, reverse_code=migrations.RunPython.noop),
    ]
