import logging
from django.core.management.base import BaseCommand
from django.utils import timezone

from cases.models import Case
from cases.services.sla_service import SLAService, CLOSED_STATES

logger = logging.getLogger('sla')


class Command(BaseCommand):
    help = 'Check SLA status for all active cases, update warnings and breaches'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            dest='dry_run',
            help='Preview changes without applying them',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - no changes will be applied'))

        cases = Case.objects.exclude(
            status__name__in=CLOSED_STATES,
        ).filter(
            sla_status__in=['active', 'warning'],
            current_sla_deadline__isnull=False,
        ).select_related('status', 'arbitrator', 'assigned_admin', 'claimant')

        total = cases.count()
        warned = 0
        breached = 0
        unchanged = 0

        self.stdout.write(f'Checking SLA status for {total} active cases...')

        for case in cases:
            from cases.models_sla import CaseSLA

            current_sla = CaseSLA.objects.filter(
                case=case, sla_status__in=['active', 'warning']
            ).first()

            if not current_sla:
                unchanged += 1
                continue

            old_status = current_sla.sla_status
            remaining = current_sla.deadline - now

            if now > current_sla.deadline:
                if dry_run:
                    self.stdout.write(
                        self.style.ERROR(
                            f'  [BREACH] {case.case_number} - '
                            f'stage={current_sla.stage}, '
                            f'deadline={current_sla.deadline}, '
                            f'overdue={now - current_sla.deadline}'
                        )
                    )
                    breached += 1
                else:
                    result = SLAService.check_and_update_status(case)
                    if result == 'breached':
                        breached += 1
                        self.stdout.write(
                            self.style.ERROR(
                                f'  [BREACH] {case.case_number} - '
                                f'stage={current_sla.stage}, '
                                f'escalation_level={current_sla.escalation_level + 1}'
                            )
                        )
                    else:
                        unchanged += 1
            else:
                total_duration = (current_sla.deadline - current_sla.started_at).total_seconds()
                remaining_seconds = remaining.total_seconds()
                threshold_pct = total_duration * 0.20
                threshold_min = 6 * 3600
                threshold = max(threshold_pct, threshold_min)

                if remaining_seconds <= threshold and old_status == 'active':
                    if dry_run:
                        self.stdout.write(
                            self.style.WARNING(
                                f'  [WARNING] {case.case_number} - '
                                f'stage={current_sla.stage}, '
                                f'deadline={current_sla.deadline}, '
                                f'remaining={remaining}'
                            )
                        )
                        warned += 1
                    else:
                        result = SLAService.check_and_update_status(case)
                        if result == 'warning':
                            warned += 1
                            self.stdout.write(
                                self.style.WARNING(
                                    f'  [WARNING] {case.case_number} - '
                                    f'stage={current_sla.stage}, '
                                    f'remaining={remaining}'
                                )
                            )
                        else:
                            unchanged += 1
                else:
                    unchanged += 1

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'SLA check complete:'))
        self.stdout.write(f'  Total cases checked: {total}')
        self.stdout.write(self.style.ERROR(f'  Breached: {breached}'))
        self.stdout.write(self.style.WARNING(f'  Warned: {warned}'))
        self.stdout.write(f'  Unchanged: {unchanged}')

        if dry_run:
            self.stdout.write(self.style.WARNING('\nDRY RUN - no changes were applied'))
