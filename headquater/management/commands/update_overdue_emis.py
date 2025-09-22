import time
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from zoneinfo import ZoneInfo

from loan.models import LoanEMISchedule, LateFeeSetting


class Command(BaseCommand):
    help = (
        "Updates overdue flags and late fees for unpaid EMIs based on due date and LateFeeSetting. "
        "Intended to run nightly after 12 AM."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run', action='store_true', default=False,
            help='Compute and log changes without saving to the database.'
        )
        parser.add_argument(
            '--tz', type=str, default='Asia/Kolkata',
            help='IANA timezone name for date computations (default: Asia/Kolkata)'
        )
        parser.add_argument(
            '--simulate-days', type=int, default=0,
            help='For testing: advance the logical "today" by N days (e.g., 1 to simulate next day).'
        )
        parser.add_argument(
            '--loop', action='store_true', default=False,
            help='Run in a loop (useful for testing only; not recommended in production).'
        )
        parser.add_argument(
            '--interval-seconds', type=int, default=120,
            help='Loop interval in seconds when --loop is provided (default: 120 seconds).'
        )
        parser.add_argument(
            '--iterations', type=int, default=0,
            help='Number of loop iterations (0 means infinite) when --loop is provided.'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        tz_name = options['tz']
        simulate_days = int(options.get('simulate_days') or 0)
        loop = bool(options.get('loop'))
        interval_seconds = int(options.get('interval_seconds') or 120)
        iterations = int(options.get('iterations') or 0)

        tz = ZoneInfo(tz_name)

        if loop:
            count = 0
            self.stdout.write(self.style.NOTICE(
                f"[update_overdue_emis] Loop mode ON: interval={interval_seconds}s, iterations={iterations or 'infinite'}"
            ))
            try:
                while True:
                    count += 1
                    self._run_once(tz, simulate_days, dry_run)
                    if iterations and count >= iterations:
                        break
                    time.sleep(max(1, interval_seconds))
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("[update_overdue_emis] Loop interrupted by user."))
            return
        else:
            self._run_once(tz, simulate_days, dry_run)

    def _run_once(self, tz: ZoneInfo, simulate_days: int, dry_run: bool):
        now = timezone.now().astimezone(tz)
        base_today = now.date()
        today = base_today + timedelta(days=simulate_days)

        # Fetch active LateFeeSetting from DB
        active_setting = LateFeeSetting.get_active()
        if not active_setting:
            self.stdout.write(self.style.WARNING(
                "[update_overdue_emis] No active LateFeeSetting found. Configure it in HQ → Loan Management (Late Fee Settings)."
            ))
            if not dry_run:
                # Without an active setting, skip applying any changes to avoid unintended zero fees
                return
            # In dry-run, continue to show what would be processed (late_fee defaults to 0.00)

        # Normalize inputs
        try:
            fee_value = Decimal(str(active_setting.fee_value)) if active_setting else Decimal('0.00')
        except (InvalidOperation, TypeError):
            fee_value = Decimal('0.00')
        try:
            grace_days = int(getattr(active_setting, 'grace_days', 0) or 0)
        except (ValueError, TypeError):
            grace_days = 0
        fee_type = getattr(active_setting, 'fee_type', 'percentage') or 'percentage'
        frequency = getattr(active_setting, 'frequency', 'monthly') or 'monthly'
        late_fee_applies_from_day = (grace_days + 1) if active_setting else None

        self.stdout.write(self.style.NOTICE(
            f"[update_overdue_emis] Start at {now.isoformat()} (local base date={base_today}, simulated date={today}, tz={tz.key})"
        ))
        if active_setting:
            self.stdout.write(self.style.NOTICE(
                f"[update_overdue_emis] Using LateFeeSetting id={active_setting.id} | type={fee_type} | value={fee_value} | frequency={frequency} | grace_days={grace_days} | applies_from_overdue_day={late_fee_applies_from_day}"
            ))

        # Fetch unpaid EMIs with installment_date strictly before today (overdue)
        qs = (
            LoanEMISchedule.objects
            .select_related('loan_application')
            .filter(paid=False, installment_date__lt=today)
            .order_by('installment_date')
        )

        updated = 0
        no_change = 0
        total = qs.count()
        self.stdout.write(self.style.NOTICE(f"[update_overdue_emis] Candidates: {total}"))

        with transaction.atomic():
            for emi in qs:
                overdue_days = (today - emi.installment_date).days
                is_overdue = overdue_days > 0

                # Defensive (QS filters paid=False, but keep this check idempotent)
                if emi.paid:
                    continue

                # Compute late fee only if beyond grace period. Supports percentage or fixed amount and accrual frequency.
                try:
                    inst_amt = Decimal(str(emi.installment_amount))
                except (InvalidOperation, TypeError):
                    inst_amt = Decimal('0.00')

                late_fee = Decimal('0.00')
                if active_setting and is_overdue and (overdue_days >= (grace_days + 1)) and (fee_value > 0):
                    # Days beyond grace
                    delta = max(0, overdue_days - grace_days)
                    # Determine number of accrual periods
                    if frequency == 'daily':
                        periods = delta
                    elif frequency == 'weekly':
                        periods = delta // 7
                    else:  # 'monthly'
                        # Calendar-based full months elapsed since (due_date + grace_days)
                        from datetime import timedelta
                        start_date = emi.installment_date + timedelta(days=grace_days)
                        # Full months difference: (Y2-Y1)*12 + (M2-M1) minus one if day-of-month not reached yet
                        months = (today.year - start_date.year) * 12 + (today.month - start_date.month)
                        if today.day < start_date.day:
                            months -= 1
                        periods = max(0, months)

                    if periods > 0:
                        if fee_type == 'percentage':
                            per_period_fee = (inst_amt * fee_value / Decimal('100.00'))
                        else:  # fixed amount per period
                            per_period_fee = fee_value
                        late_fee = (per_period_fee * periods).quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)

                changed = (
                    (emi.overdue_days or 0) != overdue_days or
                    bool(emi.is_overdue) != is_overdue or
                    Decimal(str(emi.late_fee or 0)).quantize(Decimal('0.00')) != late_fee
                )

                emi.overdue_days = overdue_days
                emi.is_overdue = is_overdue
                emi.late_fee = late_fee

                if changed:
                    updated += 1
                    if not dry_run:
                        emi.save(update_fields=['overdue_days', 'is_overdue', 'late_fee'])
                else:
                    no_change += 1

            if dry_run:
                # Rollback any accidental writes
                transaction.set_rollback(True)

        self.stdout.write(self.style.SUCCESS(
            f"[update_overdue_emis] Done. Updated={updated}, NoChange={no_change}, TotalChecked={total}."
        ))
        if dry_run:
            self.stdout.write(self.style.WARNING("[update_overdue_emis] Dry-run mode: no changes were persisted."))
