from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from accounts.models import AuditLog
from .models import Case, WorkflowState, WorkflowTransition, CaseStatusHistory


class WorkflowValidationError(Exception):
    pass


class ArbitrationAgreementRequiredError(WorkflowValidationError):
    pass


class AwardSignatureRequiredError(WorkflowValidationError):
    pass


class WorkflowService:
    
    CONSULTATION_STATES = [
        'con_draft', 'con_submitted', 'con_documents', 'con_ai_analysis',
        'con_lawyer_review', 'con_opinion_ready', 'con_delivered', 'con_closed'
    ]
    
    ARBITRATION_STATES = [
        'arb_draft', 'arb_agreement', 'arb_arbitrability', 'arb_arbitrator_appoint',
        'arb_arbitrator_accept', 'arb_conflict_disclosure', 'arb_file_build',
        'arb_procedural_order', 'arb_submissions', 'arb_expert_appoint',
        'arb_expert_report', 'arb_hearing_schedule', 'arb_hearing',
        'arb_closing_submissions', 'arb_deliberation', 'arb_award_draft',
        'arb_award_signature', 'arb_court_deposit', 'arb_closed'
    ]
    
    STATES_REQUIRING_ARBITRATION_AGREEMENT = [
        'arb_arbitrability', 'arb_arbitrator_appoint', 'arb_arbitrator_accept',
        'arb_conflict_disclosure', 'arb_file_build', 'arb_procedural_order',
        'arb_submissions', 'arb_expert_appoint', 'arb_expert_report',
        'arb_hearing_schedule', 'arb_hearing', 'arb_closing_submissions',
        'arb_deliberation', 'arb_award_draft', 'arb_award_signature',
        'arb_court_deposit', 'arb_closed'
    ]
    
    STATES_REQUIRING_AWARD_SIGNATURE = [
        'arb_court_deposit', 'arb_closed'
    ]
    
    @classmethod
    def get_workflow_path(cls, case):
        if case.case_type == 'consultation':
            return 'consultation'
        elif case.case_type == 'arbitration':
            return 'arbitration'
        return None
    
    @classmethod
    def get_initial_state(cls, case_type):
        if case_type == 'consultation':
            return WorkflowState.objects.filter(name='con_draft').first()
        elif case_type == 'arbitration':
            return WorkflowState.objects.filter(name='arb_draft').first()
        return None
    
    @classmethod
    def validate_transition(cls, case, to_state, user):
        if not case.status:
            return True, None
        
        from_state_name = case.status.name
        to_state_name = to_state.name if isinstance(to_state, WorkflowState) else to_state
        
        if from_state_name in cls.CONSULTATION_STATES and to_state_name in cls.ARBITRATION_STATES:
            return False, _('Cannot transition from consultation to arbitration path directly.')
        
        if from_state_name in cls.ARBITRATION_STATES and to_state_name in cls.CONSULTATION_STATES:
            return False, _('Cannot transition from arbitration to consultation path directly.')
        
        if to_state_name == 'arb_expert_report' and not user.is_expert:
            return False, _('Only experts can transition to expert report state.')
        
        if to_state_name in cls.STATES_REQUIRING_ARBITRATION_AGREEMENT:
            if not case.arbitration_agreement_uploaded:
                raise ArbitrationAgreementRequiredError(
                    _('Arbitration agreement must be uploaded before proceeding to this state.')
                )
            if not case.arbitration_agreement_file:
                raise ArbitrationAgreementRequiredError(
                    _('Arbitration agreement file is required.')
                )
        
        if to_state_name in cls.STATES_REQUIRING_AWARD_SIGNATURE:
            if not case.award_signed_by_arbitrator:
                raise AwardSignatureRequiredError(
                    _('Award must be signed by the arbitrator before proceeding.')
                )
        
        if to_state_name == 'arb_award_signature':
            if not case.award_text_ar and not case.award_text_en:
                return False, _('Award text must be written before signature.')
        
        transition = WorkflowTransition.objects.filter(
            from_state=case.status,
            to_state__name=to_state_name
        ).first()
        
        if not transition:
            return False, _('Invalid transition from %(from)s to %(to)s.') % {
                'from': from_state_name,
                'to': to_state_name
            }
        
        user_role = user.role
        if user_role not in transition.allowed_roles:
            return False, _('User role %(role)s is not allowed to perform this transition.') % {
                'role': user_role
            }
        
        return True, None
    
    @classmethod
    def transition_case(cls, case, to_state_name, user, notes='', ip_address=None, user_agent=''):
        to_state = WorkflowState.objects.filter(name=to_state_name).first()
        if not to_state:
            return False, _('Invalid target state: %(state)s') % {'state': to_state_name}
        
        is_valid, error_message = cls.validate_transition(case, to_state, user)
        if not is_valid:
            return False, error_message
        
        is_valid_expert, expert_error = ExpertOnlyRestriction.validate_transition_to_expert_state(case, to_state_name, user)
        if not is_valid_expert:
            return False, expert_error
        
        from_state = case.status
        
        CaseStatusHistory.objects.create(
            case=case,
            from_status=from_state,
            to_status=to_state,
            changed_by=user,
            notes=notes
        )
        
        AuditLog.objects.create(
            user=user,
            action='case_status',
            target_model='Case',
            target_id=case.id,
            details={
                'case_number': case.case_number,
                'from_state': from_state.name if from_state else None,
                'to_state': to_state.name,
                'notes': notes
            },
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        case.status = to_state
        case.save()
        
        try:
            from cases.services.sla_service import SLAService
            SLAService.transition_sla(case, to_state.name, user, ip_address, user_agent)
        except Exception as e:
            import logging
            logging.getLogger('sla').error(f"SLA transition error for case {case.case_number}: {e}")
        
        return True, None
    
    @classmethod
    def get_available_transitions(cls, case, user):
        if not case.status:
            return []
        
        transitions = WorkflowTransition.objects.filter(
            from_state=case.status,
        ).select_related('to_state')
        transitions = [t for t in transitions if isinstance(t.allowed_roles, list) and user.role in t.allowed_roles]
        
        available = []
        for transition in transitions:
            try:
                is_valid, _ = cls.validate_transition(case, transition.to_state, user)
                if is_valid:
                    available.append({
                        'to_state': transition.to_state.name,
                        'to_state_name_ar': transition.to_state.name_ar,
                        'allowed_roles': transition.allowed_roles
                    })
            except WorkflowValidationError:
                pass
        
        return available
    
    @classmethod
    def get_workflow_progress(cls, case):
        if not case.status:
            return {'progress': 0, 'total': 0, 'current': None}
        
        current_state = case.status.name
        
        if case.case_type == 'consultation':
            states = cls.CONSULTATION_STATES
        elif case.case_type == 'arbitration':
            states = cls.ARBITRATION_STATES
        else:
            return {'progress': 0, 'total': 0, 'current': current_state}
        
        try:
            current_index = states.index(current_state) + 1
        except ValueError:
            current_index = 0
        
        return {
            'progress': current_index,
            'total': len(states),
            'current': current_state,
            'percentage': int((current_index / len(states)) * 100) if states else 0
        }


def validate_arbitration_agreement_required(case):
    if case.case_type != 'arbitration':
        return True
    
    if not case.arbitration_agreement_uploaded:
        return False
    
    if not case.arbitration_agreement_file:
        return False
    
    return True


def validate_award_can_be_issued(case):
    can_issue, error = case.can_issue_award()
    return can_issue


def validate_no_ai_award_generation():
    return True


def validate_expert_only_medical_report(user, case, report_file=None):
    if not user.is_expert:
        return False, _('Only experts can upload medical/technical reports.')
    return True, None


class ExpertOnlyRestriction:
    
    EXPERT_ONLY_FIELDS = [
        'expert_report_file',
        'expert_report_date',
    ]
    
    EXPERT_ONLY_STATES = [
        'arb_expert_report'
    ]
    
    @classmethod
    def can_modify_expert_fields(cls, user):
        return user.role == 'expert'
    
    @classmethod
    def validate_expert_report_upload(cls, user, case):
        if not user.is_expert:
            return False, _('Only medical/technical experts can upload expert reports. This is a hard requirement under Saudi Arbitration Law.')
        
        if case.case_type != 'arbitration':
            return False, _('Expert reports are only applicable to arbitration cases.')
        
        return True, None
    
    @classmethod
    def validate_transition_to_expert_state(cls, case, to_state_name, user):
        if to_state_name in cls.EXPERT_ONLY_STATES:
            if not user.is_expert:
                return False, _('Only experts can transition to expert report state.')
        return True, None
