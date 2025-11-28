from decimal import Decimal, ROUND_HALF_UP

from django.db import models, transaction
from django.utils import timezone

from loan.models import LoanApplication, LoanPeriod, LoanEMISchedule, LoanRescheduleLog, LoanEMIReschedule


def _round_2(value):
    return Decimal(value).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


@transaction.atomic
def reschedule_loan_for_branch(loan_ref_no, branch_employee, penalty_rate=None, reschedule_length=None, remarks=''):
    """Reschedule a loan after original maturity for daily/weekly loans.

    Business rules:
    - Only allowed after last EMI date (maturity) has passed.
    - Only when there is outstanding balance (unpaid EMI + unpaid late fee).
    - Max 3 reschedules per LoanPeriod.
    - Daily: default 30 days at 6%%.
    - Weekly: default 5 weeks at 3%%.
    - New installment cannot be less than original installment; if it is,
      keep original size and extend the number of installments.
    """
    loan = LoanApplication.objects.select_for_update().get(loan_ref_no=loan_ref_no)

    period = loan.periods.order_by('-created_at').first()
    if not period:
        # Auto-create a minimal LoanPeriod based on existing EMI schedules and loan details
        emi_qs = loan.emi_schedules.all()
        if not emi_qs.exists():
            raise ValueError("No LoanPeriod found for this loan.")

        # Derive realizable amount and installment size from EMI schedules
        agg = emi_qs.aggregate(
            total=models.Sum('installment_amount'),
        )
        realizable_amount = agg['total'] or Decimal('0.00')
        number_of_installments = emi_qs.count()
        first_emi = emi_qs.order_by('installment_date').first()
        installment_size = first_emi.installment_amount if first_emi else Decimal('0.00')

        # Try to derive loan_amount and rate from loan_details; fall back to realizable/0
        details = loan.loan_details.order_by('-submitted_at').first()
        if details:
            loan_amount = details.loan_amount
            rate_of_interest = details.interest_rate.rate_of_interest if details.interest_rate else Decimal('0.00')
        else:
            loan_amount = realizable_amount
            rate_of_interest = Decimal('0.00')

        period = LoanPeriod.objects.create(
            loan_application=loan,
            loan_amount=loan_amount,
            rate_of_interest=rate_of_interest,
            installment_size=installment_size,
            realizable_amount=realizable_amount,
            number_of_installments=number_of_installments,
        )

    original_installment = period.original_installment_size or period.installment_size
    original_freq = period.original_frequency or 'daily'

    # Derive original principal/interest split from the first EMI (for ratio)
    first_emi = loan.emi_schedules.order_by('installment_date').first()
    if first_emi and first_emi.installment_amount:
        principal_ratio = (first_emi.principal_amount or Decimal('0.00')) / first_emi.installment_amount
        interest_ratio = (first_emi.interest_amount or Decimal('0.00')) / first_emi.installment_amount
    else:
        principal_ratio = Decimal('1.00')
        interest_ratio = Decimal('0.00')

    if original_freq == 'daily':
        default_rate = Decimal('6.00')
        default_length = 30
        reschedule_unit = 'days'
    elif original_freq == 'weekly':
        default_rate = Decimal('3.00')
        default_length = 5
        reschedule_unit = 'weeks'
    else:
        raise ValueError("Reschedule is supported only for daily and weekly loans.")

    penalty_rate = Decimal(str(penalty_rate)) if penalty_rate is not None else default_rate
    reschedule_length = int(reschedule_length or default_length)

    if period.reschedule_count >= 3:
        raise ValueError("Maximum 3 reschedules already used for this loan.")

    last_emi = loan.emi_schedules.order_by('-installment_date').first()
    if not last_emi:
        raise ValueError("No EMI schedule found for this loan.")

    today = timezone.now().date()
    if today <= last_emi.installment_date:
        raise ValueError("Reschedule is allowed only after the loan period has expired.")

    unpaid_qs = loan.emi_schedules.filter(paid=False)
    outstanding = unpaid_qs.aggregate(
        total=models.Sum('installment_amount') + models.Sum('late_fee')
    )['total'] or Decimal('0.00')
    outstanding = _round_2(outstanding)

    if outstanding <= 0:
        raise ValueError("No outstanding balance to reschedule.")

    penalty_amount = _round_2(outstanding * penalty_rate / Decimal('100'))
    new_balance = _round_2(outstanding + penalty_amount)

    if reschedule_length <= 0:
        raise ValueError("Reschedule length must be positive.")

    new_installment_raw = new_balance / Decimal(reschedule_length)

    if new_installment_raw >= original_installment:
        # Normal case: evenly spread over the chosen reschedule length
        new_installment = _round_2(new_installment_raw)
        new_num_inst = reschedule_length
    else:
        # If the computed installment is lower than the previous EMI,
        # keep the EMI count at the floor of (new_balance / original_installment)
        # and recalculate the EMI amount as new_balance / new_num_inst so that
        # each EMI is slightly higher than the previous EMI.
        q = int(new_balance / original_installment)
        if q <= 0:
            q = 1
        new_num_inst = q
        new_installment = _round_2(new_balance / Decimal(new_num_inst))

    # Start the new rescheduled EMIs from the day after today (reschedule date)
    start_date = today
    delta_days = 1 if original_freq == 'daily' else 7

    # Compute principal/interest per installment based on original split ratios
    principal_per_inst = _round_2(new_installment * principal_ratio)
    interest_per_inst = _round_2(new_installment * interest_ratio)

    # Build schedule rows purely for logging/snapshot purposes.
    # We intentionally do NOT modify existing LoanEMISchedule rows here.
    schedule_rows = []
    for i in range(1, new_num_inst + 1):
        # First installment is always the next day after today.
        # Subsequent installments are spaced by delta_days (1 for daily, 7 for weekly)
        offset_days = 1 + (i - 1) * delta_days
        installment_date = start_date + timezone.timedelta(days=offset_days)
        schedule_rows.append({
            'installment_date': installment_date,
            'frequency': original_freq,
            'installment_amount': new_installment,
            'principal_amount': principal_per_inst,
            'interest_amount': interest_per_inst,
        })

    period.reschedule_count += 1
    if period.original_installment_size is None:
        period.original_installment_size = original_installment
    if period.original_frequency is None:
        period.original_frequency = original_freq
    # period.remaining_balance = new_balance
    period.save(update_fields=[
        'reschedule_count',
        'original_installment_size',
        'original_frequency',
        'remaining_balance',
    ])

    log = LoanRescheduleLog.objects.create(
        loan_application=loan,
        period=period,
        reschedule_no=period.reschedule_count,
        old_outstanding=outstanding,
        penalty_rate=penalty_rate,
        penalty_amount=penalty_amount,
        new_total_balance=new_balance,
        new_installment_amount=new_installment,
        new_number_of_installments=new_num_inst,
        reschedule_unit=reschedule_unit,
        reschedule_length=reschedule_length,
        remarks=remarks or '',
        created_by=branch_employee,
    )

    # Create EMI reschedule snapshot linked to this log
    for row in schedule_rows:
        LoanEMIReschedule.objects.create(
            loan_application=loan,
            reschedule_log=log,
            installment_date=row['installment_date'],
            frequency=row['frequency'],
            installment_amount=row['installment_amount'],
            principal_amount=row['principal_amount'],
            interest_amount=row['interest_amount'],
        )

    # Mark existing EMI schedules for this loan as rescheduled (flag only; no amount/date change)
    LoanEMISchedule.objects.filter(loan_application=loan).update(reschedule=1)

    return {
        "loan_ref_no": loan.loan_ref_no,
        "outstanding": str(outstanding),
        "penalty_rate": str(penalty_rate),
        "penalty_amount": str(penalty_amount),
        "new_balance": str(new_balance),
        "new_installment": str(new_installment),
        "new_number_of_installments": new_num_inst,
        "reschedule_count": period.reschedule_count,
        "frequency": original_freq,
    }
