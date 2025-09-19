from django.apps import AppConfig


class LoanConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'loan'

    def ready(self):
        # Auto-run a lightweight updater only in development server
        # This will run every 120 seconds to update overdue EMI flags/late fees.
        # It is guarded to avoid double start with Django's autoreloader.
        import os
        from django.conf import settings
        if not getattr(settings, 'DEBUG', False):
            return
        # In dev, runserver starts the app twice; RUN_MAIN ensures we only start in the reloader main process
        if os.environ.get('RUN_MAIN') != 'true':
            return

        import threading
        import time
        from django.utils import timezone
        from zoneinfo import ZoneInfo
        from decimal import Decimal, ROUND_HALF_UP
        from datetime import timedelta
        from loan.models import LoanEMISchedule, LateFeeSetting

        def _update_once():
            try:
                tz = ZoneInfo(getattr(settings, 'TIME_ZONE', 'Asia/Kolkata'))
                now = timezone.now().astimezone(tz)
                today = now.date()
                setting = LateFeeSetting.get_active()
                if not setting:
                    return
                grace_days = setting.grace_days
                percentage = Decimal(str(setting.percentage))
                qs = (
                    LoanEMISchedule.objects
                    .select_related('loan_application')
                    .filter(paid=False, installment_date__lt=today)
                    .order_by('installment_date')
                )
                for emi in qs:
                    overdue_days = (today - emi.installment_date).days
                    is_overdue = overdue_days > 0
                    # Apply late fee from first day beyond grace: threshold = grace_days + 1
                    if (not emi.paid) and is_overdue and (overdue_days >= (grace_days + 1)) and (percentage > 0):
                        inst_amt = Decimal(str(emi.installment_amount))
                        fee = (inst_amt * percentage / Decimal('100.00'))
                        late_fee = fee.quantize(Decimal('0.00'), rounding=ROUND_HALF_UP)
                    # else:
                    #     late_fee = Decimal('0.00')
                    # changed = (
                    #     (emi.overdue_days or 0) != overdue_days or
                    #     bool(emi.is_overdue) != is_overdue or
                    #     Decimal(str(emi.late_fee or 0)).quantize(Decimal('0.00')) != late_fee
                    # )
                    # if changed:
                        emi.overdue_days = overdue_days
                        emi.is_overdue = is_overdue
                        emi.late_fee = late_fee
                        emi.save(update_fields=['overdue_days', 'is_overdue', 'late_fee'])
            except Exception:
                # Silently ignore errors in dev loop to avoid crashing runserver
                pass

        def _loop():
            daily_at = getattr(settings, 'EMI_OVERDUE_DEV_DAILY_AT', '00:05')  # format HH:MM
            use_daily = bool(daily_at)
            interval = int(getattr(settings, 'EMI_OVERDUE_DEV_INTERVAL_SECONDS', 60))

            # Track last run date to avoid multiple runs per day in daily mode
            last_run_date = {'date': None}

            while True:
                try:
                    if use_daily:
                        # Daily mode: run once per day after the configured time (default 00:05)
                        try:
                            target_hour, target_minute = [int(p) for p in str(daily_at).split(':', 1)]
                        except Exception:
                            target_hour, target_minute = 0, 5
                        tz = ZoneInfo(getattr(settings, 'TIME_ZONE', 'Asia/Kolkata'))
                        now = timezone.now().astimezone(tz)
                        if last_run_date['date'] != now.date():
                            if (now.hour > target_hour) or (now.hour == target_hour and now.minute >= target_minute):
                                _update_once()
                                last_run_date['date'] = now.date()
                        # Poll every 30s to catch the window soon after the target time
                        time.sleep(30)
                    else:
                        # Interval mode: run every N seconds
                        _update_once()
                        time.sleep(max(1, interval))
                except Exception:
                    # Never crash the loop in dev
                    time.sleep(max(1, interval))

        # Start daemon thread
        t = threading.Thread(target=_loop, name='emi-overdue-dev-updater', daemon=True)
        t.start()
