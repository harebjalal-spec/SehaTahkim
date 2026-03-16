import datetime
import logging
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger('sla')

SLA_STAGE_MAP = {
    'New': ('initial_review', datetime.timedelta(hours=24)),
    'con_draft': ('initial_review', datetime.timedelta(hours=24)),
    'con_submitted': ('initial_review', datetime.timedelta(hours=24)),
    'arb_draft': ('initial_review', datetime.timedelta(hours=24)),
    'arb_agreement': ('initial_review', datetime.timedelta(hours=24)),

    'con_documents': ('document_review', datetime.timedelta(hours=48)),
    'arb_arbitrability': ('document_review', datetime.timedelta(hours=48)),
    'arb_arbitrator_appoint': ('document_review', datetime.timedelta(hours=48)),
    'arb_arbitrator_accept': ('document_review', datetime.timedelta(hours=48)),
    'arb_conflict_disclosure': ('document_review', datetime.timedelta(hours=48)),
    'arb_file_build': ('document_review', datetime.timedelta(hours=48)),

    'arb_procedural_order': ('opponent_response', datetime.timedelta(days=5)),
    'arb_submissions': ('opponent_response', datetime.timedelta(days=5)),

    'con_ai_analysis': ('preliminary_decision', datetime.timedelta(days=7)),
    'con_lawyer_review': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_expert_appoint': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_expert_report': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_hearing_schedule': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_hearing': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_closing_submissions': ('preliminary_decision', datetime.timedelta(days=7)),
    'arb_deliberation': ('preliminary_decision', datetime.timedelta(days=7)),

    'con_opinion_ready': ('final_resolution', datetime.timedelta(days=30)),
    'con_delivered': ('final_resolution', datetime.timedelta(days=30)),
    'arb_award_draft': ('final_resolution', datetime.timedelta(days=30)),
    'arb_award_signature': ('final_resolution', datetime.timedelta(days=30)),
    'arb_court_deposit': ('final_resolution', datetime.timedelta(days=30)),
}

CLOSED_STATES = ['con_closed', 'arb_closed']

WARNING_THRESHOLD_PERCENT = 0.20
WARNING_THRESHOLD_MIN_HOURS = 6


class SLAService:

    @classmethod
    def initialize_sla(cls, case):
        from cases.models_sla import CaseSLA

        state_name = case.status.name if case.status else None
        if not state_name or state_name in CLOSED_STATES:
            return None

        stage_info = SLA_STAGE_MAP.get(state_name)
        if not stage_info:
            return None

        stage, duration = stage_info
        now = timezone.now()
        deadline = now + duration

        sla = CaseSLA.objects.create(
            case=case,
            stage=stage,
            sla_status='active',
            sla_priority=cls._determine_priority(case),
            deadline=deadline,
            started_at=now,
        )

        case.sla_status = 'active'
        case.current_sla_deadline = deadline
        case.sla_warning_sent = False
        case.sla_breached_at = None
        case.save(update_fields=[
            'sla_status', 'current_sla_deadline',
            'sla_warning_sent', 'sla_breached_at',
        ])

        cls._log_audit(case, None, 'sla_initialized', {
            'stage': stage,
            'deadline': deadline.isoformat(),
        })

        logger.info(f"SLA initialized for case {case.case_number}: stage={stage}, deadline={deadline}")
        return sla

    @classmethod
    def transition_sla(cls, case, new_state_name, user=None, ip_address=None, user_agent=''):
        from cases.models_sla import CaseSLA

        current_sla = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning', 'paused']
        ).first()

        if current_sla:
            current_sla.sla_status = 'completed'
            current_sla.completed_at = timezone.now()
            current_sla.save(update_fields=['sla_status', 'completed_at', 'updated_at'])

        if new_state_name in CLOSED_STATES:
            case.sla_status = 'completed'
            case.current_sla_deadline = None
            case.save(update_fields=['sla_status', 'current_sla_deadline'])
            cls._log_audit(case, user, 'sla_completed', {
                'final_state': new_state_name,
            }, ip_address, user_agent)
            return None

        stage_info = SLA_STAGE_MAP.get(new_state_name)
        if not stage_info:
            return None

        stage, duration = stage_info
        now = timezone.now()
        deadline = now + duration

        new_sla = CaseSLA.objects.create(
            case=case,
            stage=stage,
            sla_status='active',
            sla_priority=cls._determine_priority(case),
            deadline=deadline,
            started_at=now,
        )

        case.sla_status = 'active'
        case.current_sla_deadline = deadline
        case.sla_warning_sent = False
        case.save(update_fields=[
            'sla_status', 'current_sla_deadline', 'sla_warning_sent',
        ])

        cls._log_audit(case, user, 'sla_stage_changed', {
            'stage': stage,
            'deadline': deadline.isoformat(),
            'new_state': new_state_name,
        }, ip_address, user_agent)

        return new_sla

    @classmethod
    def check_and_update_status(cls, case):
        from cases.models_sla import CaseSLA

        current_sla = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning']
        ).first()

        if not current_sla:
            return None

        now = timezone.now()
        old_status = current_sla.sla_status

        if now > current_sla.deadline:
            current_sla.sla_status = 'breached'
            current_sla.breached_at = now
            current_sla.escalation_level += 1
            current_sla.save(update_fields=[
                'sla_status', 'breached_at', 'escalation_level', 'updated_at',
            ])

            case.sla_status = 'breached'
            case.sla_breached_at = now
            case.escalation_level = current_sla.escalation_level
            case.save(update_fields=[
                'sla_status', 'sla_breached_at', 'escalation_level',
            ])

            if old_status != 'breached':
                cls._create_breach_notification(case, current_sla)
                cls._log_audit(case, None, 'sla_breached', {
                    'stage': current_sla.stage,
                    'deadline': current_sla.deadline.isoformat(),
                    'escalation_level': current_sla.escalation_level,
                })

            return 'breached'

        remaining = (current_sla.deadline - now).total_seconds()
        total = (current_sla.deadline - current_sla.started_at).total_seconds()
        threshold_pct = total * WARNING_THRESHOLD_PERCENT
        threshold_min = WARNING_THRESHOLD_MIN_HOURS * 3600
        threshold = max(threshold_pct, threshold_min)

        if remaining <= threshold and old_status == 'active':
            current_sla.sla_status = 'warning'
            current_sla.warning_sent = True
            current_sla.save(update_fields=['sla_status', 'warning_sent', 'updated_at'])

            case.sla_status = 'warning'
            case.sla_warning_sent = True
            case.save(update_fields=['sla_status', 'sla_warning_sent'])

            cls._create_warning_notification(case, current_sla)
            cls._log_audit(case, None, 'sla_warning', {
                'stage': current_sla.stage,
                'deadline': current_sla.deadline.isoformat(),
                'remaining_seconds': remaining,
            })

            return 'warning'

        return 'active'

    @classmethod
    def pause_sla(cls, case, reason, user, ip_address=None, user_agent=''):
        from cases.models_sla import CaseSLA

        current_sla = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning']
        ).first()

        if not current_sla:
            return False, _('No active SLA to pause.')

        now = timezone.now()
        current_sla.sla_status = 'paused'
        current_sla.paused_at = now
        current_sla.pause_reason = reason
        current_sla.save(update_fields=[
            'sla_status', 'paused_at', 'pause_reason', 'updated_at',
        ])

        case.sla_status = 'paused'
        case.sla_paused_at = now
        case.pause_reason = reason
        case.save(update_fields=['sla_status', 'sla_paused_at', 'pause_reason'])

        cls._log_audit(case, user, 'sla_paused', {
            'reason': reason,
            'stage': current_sla.stage,
        }, ip_address, user_agent)

        return True, _('SLA paused successfully.')

    @classmethod
    def resume_sla(cls, case, user, ip_address=None, user_agent=''):
        from cases.models_sla import CaseSLA

        current_sla = CaseSLA.objects.filter(
            case=case, sla_status='paused'
        ).first()

        if not current_sla:
            return False, _('No paused SLA to resume.')

        now = timezone.now()
        paused_duration = now - current_sla.paused_at
        current_sla.total_paused_duration += paused_duration
        current_sla.deadline += paused_duration
        current_sla.sla_status = 'active'
        current_sla.paused_at = None
        current_sla.save(update_fields=[
            'total_paused_duration', 'deadline', 'sla_status', 'paused_at', 'updated_at',
        ])

        case.sla_status = 'active'
        case.sla_paused_at = None
        case.current_sla_deadline = current_sla.deadline
        case.total_paused_duration += paused_duration
        case.save(update_fields=[
            'sla_status', 'sla_paused_at', 'current_sla_deadline', 'total_paused_duration',
        ])

        cls._log_audit(case, user, 'sla_resumed', {
            'paused_duration_seconds': paused_duration.total_seconds(),
            'new_deadline': current_sla.deadline.isoformat(),
            'stage': current_sla.stage,
        }, ip_address, user_agent)

        return True, _('SLA resumed successfully. Deadline extended.')

    @classmethod
    def override_deadline(cls, case, new_deadline, reason, user, ip_address=None, user_agent=''):
        from cases.models_sla import CaseSLA

        current_sla = CaseSLA.objects.filter(
            case=case, sla_status__in=['active', 'warning', 'breached', 'paused']
        ).first()

        if not current_sla:
            return False, _('No SLA record found to override.')

        old_deadline = current_sla.deadline
        current_sla.deadline = new_deadline
        current_sla.override_reason = reason
        current_sla.overridden_by = user
        current_sla.overridden_at = timezone.now()

        if new_deadline > timezone.now():
            current_sla.sla_status = 'active'
            current_sla.breached_at = None

        current_sla.save(update_fields=[
            'deadline', 'override_reason', 'overridden_by', 'overridden_at',
            'sla_status', 'breached_at', 'updated_at',
        ])

        case.current_sla_deadline = new_deadline
        case.sla_status = current_sla.sla_status
        case.save(update_fields=['current_sla_deadline', 'sla_status'])

        cls._log_audit(case, user, 'sla_override', {
            'old_deadline': old_deadline.isoformat(),
            'new_deadline': new_deadline.isoformat(),
            'reason': reason,
            'stage': current_sla.stage,
        }, ip_address, user_agent)

        return True, _('SLA deadline overridden successfully.')

    @classmethod
    def get_time_remaining(cls, case):
        if not case.current_sla_deadline:
            return None
        if case.sla_status in ('completed', 'paused'):
            return None
        remaining = case.current_sla_deadline - timezone.now()
        return remaining if remaining.total_seconds() > 0 else datetime.timedelta(0)

    @classmethod
    def get_sla_metrics(cls):
        from cases.models_sla import CaseSLA
        from cases.models import Case
        from django.db.models import Avg, Count, F, Q

        active_cases = Case.objects.exclude(
            status__name__in=CLOSED_STATES
        ).count()

        sla_stats = CaseSLA.objects.aggregate(
            total=Count('id'),
            breached=Count('id', filter=Q(sla_status='breached')),
            warning=Count('id', filter=Q(sla_status='warning')),
            active=Count('id', filter=Q(sla_status='active')),
            completed=Count('id', filter=Q(sla_status='completed')),
            paused=Count('id', filter=Q(sla_status='paused')),
        )

        completed_slas = CaseSLA.objects.filter(sla_status='completed', completed_at__isnull=False)
        avg_completion = None
        if completed_slas.exists():
            durations = [(s.completed_at - s.started_at).total_seconds() for s in completed_slas[:100]]
            if durations:
                avg_completion = sum(durations) / len(durations)

        total_resolved = sla_stats['completed'] + sla_stats['breached']
        compliance_rate = 0
        if total_resolved > 0:
            compliance_rate = round((sla_stats['completed'] / total_resolved) * 100, 1)

        near_deadline = Case.objects.filter(
            sla_status='warning',
        ).exclude(status__name__in=CLOSED_STATES).count()

        breached_cases = Case.objects.filter(
            sla_status='breached',
        ).exclude(status__name__in=CLOSED_STATES).count()

        stage_counts = {}
        for stage_code, stage_label in CaseSLA.SLA_STAGE_CHOICES:
            stage_counts[stage_code] = CaseSLA.objects.filter(
                stage=stage_code, sla_status__in=['active', 'warning']
            ).count()

        return {
            'active_cases': active_cases,
            'near_deadline': near_deadline,
            'breached_cases': breached_cases,
            'sla_stats': sla_stats,
            'compliance_rate': compliance_rate,
            'avg_completion_seconds': avg_completion,
            'stage_counts': stage_counts,
        }

    @classmethod
    def _determine_priority(cls, case):
        if case.case_type == 'arbitration':
            if case.harm_type in ('wrongful_death', 'surgical_error'):
                return 'critical'
            return 'high'
        return 'medium'

    @classmethod
    def _log_audit(cls, case, user, action, details, ip_address=None, user_agent=''):
        from accounts.models import AuditLog
        AuditLog.objects.create(
            user=user,
            action=action,
            target_model='CaseSLA',
            target_id=case.id,
            details={'case_number': case.case_number, **details},
            ip_address=ip_address or '0.0.0.0',
            user_agent=user_agent,
        )

    @classmethod
    def _create_breach_notification(cls, case, sla):
        from messaging.models import Notification

        recipients = set()
        if case.arbitrator:
            recipients.add(case.arbitrator)
        if case.assigned_admin:
            recipients.add(case.assigned_admin)
        if case.claimant:
            recipients.add(case.claimant)

        from accounts.models import User
        admins = User.objects.filter(role__in=['admin', 'system_admin'], is_active=True)
        for admin in admins:
            recipients.add(admin)

        for recipient in recipients:
            Notification.objects.create(
                user=recipient,
                notification_type='case_update',
                title=_('SLA Breached'),
                message=_(
                    'Case %(case)s has breached its SLA deadline for stage: %(stage)s. '
                    'Escalation level: %(level)s.'
                ) % {
                    'case': case.case_number,
                    'stage': sla.get_stage_display(),
                    'level': sla.escalation_level,
                },
                link=f'/cases/{case.case_number}/',
            )

    @classmethod
    def _create_warning_notification(cls, case, sla):
        from messaging.models import Notification

        recipients = set()
        if case.arbitrator:
            recipients.add(case.arbitrator)
        if case.assigned_admin:
            recipients.add(case.assigned_admin)

        for recipient in recipients:
            Notification.objects.create(
                user=recipient,
                notification_type='case_update',
                title=_('SLA Warning'),
                message=_(
                    'Case %(case)s is approaching its SLA deadline for stage: %(stage)s. '
                    'Deadline: %(deadline)s.'
                ) % {
                    'case': case.case_number,
                    'stage': sla.get_stage_display(),
                    'deadline': sla.deadline.strftime('%Y-%m-%d %H:%M'),
                },
                link=f'/cases/{case.case_number}/',
            )
