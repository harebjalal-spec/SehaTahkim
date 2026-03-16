from django.core.management.base import BaseCommand
from django.contrib.sites.models import Site
from accounts.models import User
from cases.models import WorkflowState, WorkflowTransition
from legal_library.models import LegalDocument, LegalDocumentVersion, LegalChunk, Law, LawArticle


class Command(BaseCommand):
    help = 'Seed initial data for SehaTahkim'

    def handle(self, *args, **options):
        self.stdout.write('Seeding data...')
        
        self.create_site()
        self.create_users()
        self.create_workflow_states()
        self.create_helpful_links()
        self.create_sample_legal_documents()
        self.create_saudi_laws()
        
        self.stdout.write(self.style.SUCCESS('Data seeded successfully!'))
        self.stdout.write(self.style.WARNING('IMPORTANT: Change all default passwords before production use!'))

    def create_site(self):
        site, created = Site.objects.get_or_create(id=1)
        site.domain = 'sehatakim.local'
        site.name = 'SehaTahkim'
        site.save()
        self.stdout.write(f'  Site: {site.domain}')

    def create_users(self):
        # System Admin
        sys_admin, created = User.objects.get_or_create(
            email='sysadmin@sehatakim.local',
            defaults={
                'full_name': 'System Administrator',
                'full_name_ar': 'مدير النظام',
                'role': 'system_admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            sys_admin.set_password('SysAdmin@12345')
            sys_admin.save()
            self.stdout.write(f'  System Admin: sysadmin@sehatakim.local / SysAdmin@12345')
        
        # Admin
        admin, created = User.objects.get_or_create(
            email='admin@sehatakim.local',
            defaults={
                'full_name': 'Administrator',
                'full_name_ar': 'إداري',
                'role': 'admin',
                'is_staff': True,
            }
        )
        if created:
            admin.set_password('Admin@12345')
            admin.save()
            self.stdout.write(f'  Admin: admin@sehatakim.local / Admin@12345')
        
        # Arbitrator
        arbitrator, created = User.objects.get_or_create(
            email='arbitrator@sehatakim.local',
            defaults={
                'full_name': 'Test Arbitrator',
                'full_name_ar': 'محكم تجريبي',
                'role': 'arbitrator',
                'license_number': 'ARB-001',
                'experience_years': 10,
            }
        )
        if created:
            arbitrator.set_password('Arbitrator@12345')
            arbitrator.save()
            self.stdout.write(f'  Arbitrator: arbitrator@sehatakim.local / Arbitrator@12345')
        
        # Lawyer
        lawyer, created = User.objects.get_or_create(
            email='lawyer@sehatakim.local',
            defaults={
                'full_name': 'Test Lawyer',
                'full_name_ar': 'محامي تجريبي',
                'role': 'lawyer',
                'license_number': 'LAW-001',
                'experience_years': 5,
            }
        )
        if created:
            lawyer.set_password('Lawyer@12345')
            lawyer.save()
            self.stdout.write(f'  Lawyer: lawyer@sehatakim.local / Lawyer@12345')
        
        # Client
        client, created = User.objects.get_or_create(
            email='client@sehatakim.local',
            defaults={
                'full_name': 'Test Client',
                'full_name_ar': 'عميل تجريبي',
                'role': 'client',
            }
        )
        if created:
            client.set_password('Client@12345')
            client.save()
            self.stdout.write(f'  Client: client@sehatakim.local / Client@12345')
        
        # Expert
        expert, created = User.objects.get_or_create(
            email='expert@sehatakim.local',
            defaults={
                'full_name': 'Test Medical Expert',
                'full_name_ar': 'خبير طبي تجريبي',
                'role': 'expert',
                'specialization': 'Medical Expert',
                'experience_years': 15,
            }
        )
        if created:
            expert.set_password('Expert@12345')
            expert.save()
            self.stdout.write(f'  Expert: expert@sehatakim.local / Expert@12345')

    def create_workflow_states(self):
        consultation_states = [
            ('con_draft', 'مسودة استشارة', 1, 'consultation'),
            ('con_submitted', 'استشارة مقدمة', 2, 'consultation'),
            ('con_documents', 'رفع المستندات', 3, 'consultation'),
            ('con_ai_analysis', 'تحليل قانوني بالذكاء الاصطناعي', 4, 'consultation'),
            ('con_lawyer_review', 'مراجعة المحامي', 5, 'consultation'),
            ('con_opinion_ready', 'الرأي القانوني جاهز', 6, 'consultation'),
            ('con_delivered', 'تم تسليم الرأي', 7, 'consultation'),
            ('con_closed', 'الاستشارة مغلقة', 8, 'consultation'),
        ]
        
        arbitration_states = [
            ('arb_draft', 'مسودة تحكيم', 101, 'arbitration'),
            ('arb_agreement', 'رفع اتفاق التحكيم', 102, 'arbitration'),
            ('arb_arbitrability', 'فحص قابلية التحكيم', 103, 'arbitration'),
            ('arb_arbitrator_appoint', 'تعيين المحكم', 104, 'arbitration'),
            ('arb_arbitrator_accept', 'قبول المحكم', 105, 'arbitration'),
            ('arb_conflict_disclosure', 'الإفصاح عن تعارض المصالح', 106, 'arbitration'),
            ('arb_file_build', 'بناء ملف القضية', 107, 'arbitration'),
            ('arb_procedural_order', 'الأمر الإجرائي', 108, 'arbitration'),
            ('arb_submissions', 'تبادل المذكرات', 109, 'arbitration'),
            ('arb_expert_appoint', 'تعيين الخبير', 110, 'arbitration'),
            ('arb_expert_report', 'تقرير الخبير', 111, 'arbitration'),
            ('arb_hearing_schedule', 'جدولة الجلسة', 112, 'arbitration'),
            ('arb_hearing', 'انعقاد الجلسة', 113, 'arbitration'),
            ('arb_closing_submissions', 'المذكرات الختامية', 114, 'arbitration'),
            ('arb_deliberation', 'المداولة', 115, 'arbitration'),
            ('arb_award_draft', 'صياغة الحكم', 116, 'arbitration'),
            ('arb_award_signature', 'توقيع الحكم', 117, 'arbitration'),
            ('arb_court_deposit', 'ملف الإيداع بالمحكمة', 118, 'arbitration'),
            ('arb_closed', 'التحكيم مغلق', 119, 'arbitration'),
        ]
        
        all_states = consultation_states + arbitration_states
        
        created_states = {}
        for name, name_ar, order, path in all_states:
            state, created = WorkflowState.objects.get_or_create(
                name=name,
                defaults={'name_ar': name_ar, 'order': order}
            )
            created_states[name] = state
            if created:
                self.stdout.write(f'  State: {name} ({path})')
        
        consultation_transitions = [
            ('con_draft', 'con_submitted', ['client', 'lawyer']),
            ('con_submitted', 'con_documents', ['client', 'lawyer']),
            ('con_documents', 'con_ai_analysis', ['lawyer']),
            ('con_ai_analysis', 'con_lawyer_review', ['lawyer']),
            ('con_lawyer_review', 'con_opinion_ready', ['lawyer']),
            ('con_opinion_ready', 'con_delivered', ['lawyer']),
            ('con_delivered', 'con_closed', ['admin', 'system_admin']),
        ]
        
        arbitration_transitions = [
            ('arb_draft', 'arb_agreement', ['client', 'lawyer']),
            ('arb_agreement', 'arb_arbitrability', ['admin', 'system_admin']),
            ('arb_arbitrability', 'arb_arbitrator_appoint', ['admin', 'system_admin']),
            ('arb_arbitrator_appoint', 'arb_arbitrator_accept', ['arbitrator']),
            ('arb_arbitrator_accept', 'arb_conflict_disclosure', ['arbitrator']),
            ('arb_conflict_disclosure', 'arb_file_build', ['lawyer', 'client']),
            ('arb_file_build', 'arb_procedural_order', ['arbitrator']),
            ('arb_procedural_order', 'arb_submissions', ['lawyer', 'client']),
            ('arb_submissions', 'arb_expert_appoint', ['arbitrator']),
            ('arb_submissions', 'arb_hearing_schedule', ['arbitrator']),
            ('arb_expert_appoint', 'arb_expert_report', ['expert']),
            ('arb_expert_report', 'arb_hearing_schedule', ['arbitrator']),
            ('arb_hearing_schedule', 'arb_hearing', ['arbitrator']),
            ('arb_hearing', 'arb_closing_submissions', ['lawyer', 'client']),
            ('arb_closing_submissions', 'arb_deliberation', ['arbitrator']),
            ('arb_deliberation', 'arb_award_draft', ['arbitrator']),
            ('arb_award_draft', 'arb_award_signature', ['arbitrator']),
            ('arb_award_signature', 'arb_court_deposit', ['admin', 'system_admin']),
            ('arb_court_deposit', 'arb_closed', ['admin', 'system_admin']),
        ]
        
        all_transitions = consultation_transitions + arbitration_transitions
        
        for from_name, to_name, roles in all_transitions:
            if from_name in created_states and to_name in created_states:
                WorkflowTransition.objects.get_or_create(
                    from_state=created_states[from_name],
                    to_state=created_states[to_name],
                    defaults={'allowed_roles': roles}
                )

    def create_helpful_links(self):
        from django.core.management import call_command
        call_command('seed_helpful_links')

    def create_sample_legal_documents(self):
        admin = User.objects.filter(role='admin').first()
        
        sample_content = """
Medical Malpractice Guidelines

Article 1: Definition
Medical malpractice refers to professional negligence by a healthcare provider in which treatment provided falls below the accepted standard of practice and causes injury or death to the patient.

Article 2: Standard of Care
Healthcare providers must adhere to the standard of care expected of a reasonably competent practitioner in the same field of medicine.

Article 3: Burden of Proof
The claimant bears the burden of proving that the healthcare provider breached the standard of care and that this breach directly caused the injury.

Article 4: Documentation Requirements
All medical records, prescriptions, and treatment notes must be properly documented and retained for the legally required period.

Article 5: Expert Testimony
Cases may require expert medical testimony to establish the standard of care and whether it was breached.
"""
        
        doc, created = LegalDocument.objects.get_or_create(
            title='Medical Malpractice Guidelines',
            defaults={
                'title_ar': 'إرشادات الخطأ الطبي',
                'category': 'guideline',
                'description': 'Guidelines for medical malpractice arbitration',
                'description_ar': 'إرشادات للتحكيم في قضايا الخطأ الطبي',
                'is_enabled': True,
                'created_by': admin
            }
        )
        
        if created:
            version = LegalDocumentVersion.objects.create(
                document=doc,
                version_number=1,
                content=sample_content,
                created_by=admin
            )
            
            chunks = sample_content.split('\n\n')
            for i, chunk in enumerate(chunks):
                if chunk.strip():
                    LegalChunk.objects.create(
                        document_version=version,
                        content=chunk.strip(),
                        chunk_index=i,
                        metadata={'source': doc.title}
                    )
            
            self.stdout.write(f'  Legal Doc: {doc.title}')

    def create_saudi_laws(self):
        admin = User.objects.filter(role__in=['admin', 'system_admin']).first()
        
        saudi_laws = [
            {
                'title_ar': 'نظام المسؤولية الطبية والصحية',
                'title_en': 'Medical and Health Liability Law',
                'category': 'medical_liability',
                'year': 2019,
                'articles': [
                    ('1', 'يُقصد بالخطأ الطبي: كل تصرف من الممارس الصحي يخالف القواعد المهنية المتعارف عليها وتنتج عنه أضرار للمريض.'),
                    ('2', 'يتحمل الممارس الصحي المسؤولية المدنية والجزائية عن الأخطاء الطبية التي يرتكبها أثناء ممارسته للمهنة.'),
                    ('3', 'تُشكل لجان طبية شرعية للنظر في قضايا الأخطاء الطبية وتحديد المسؤولية والتعويض.'),
                    ('4', 'يحق للمتضرر المطالبة بالتعويض العادل عن الأضرار الناتجة عن الخطأ الطبي.'),
                    ('5', 'يجوز للمحكمة الاستعانة بالخبراء الطبيين لتقييم الأخطاء الطبية.'),
                ]
            },
            {
                'title_ar': 'نظام مزاولة المهن الصحية',
                'title_en': 'Health Professions Practice Law',
                'category': 'health_professions_law',
                'year': 2005,
                'articles': [
                    ('1', 'لا يجوز ممارسة أي مهنة صحية إلا بعد الحصول على ترخيص من الجهة المختصة.'),
                    ('2', 'يلتزم الممارس الصحي بالحفاظ على سرية المعلومات الطبية للمريض.'),
                    ('3', 'يجب على الممارس الصحي اتباع الأصول والقواعد المهنية المعتمدة.'),
                    ('4', 'يُحظر على الممارس الصحي رفض علاج الحالات الطارئة.'),
                ]
            },
            {
                'title_ar': 'نظام حماية البيانات الشخصية',
                'title_en': 'Personal Data Protection Law (PDPL)',
                'category': 'data_protection',
                'year': 2021,
                'articles': [
                    ('1', 'يهدف هذا النظام إلى حماية البيانات الشخصية والخصوصية.'),
                    ('2', 'لا يجوز جمع البيانات الشخصية إلا بموافقة صاحبها أو بناءً على سند نظامي.'),
                    ('3', 'تُعد البيانات الصحية من البيانات الحساسة التي تستوجب حماية إضافية.'),
                    ('4', 'يحق لصاحب البيانات طلب تصحيح بياناته أو حذفها.'),
                ]
            },
            {
                'title_ar': 'نظام التحكيم السعودي',
                'title_en': 'Saudi Arbitration Law',
                'category': 'arbitration',
                'year': 2012,
                'articles': [
                    ('1', 'التحكيم وسيلة لفض المنازعات بين الأطراف بواسطة محكم أو أكثر.'),
                    ('2', 'يجب أن يكون اتفاق التحكيم مكتوباً.'),
                    ('3', 'يصدر حكم التحكيم بأغلبية الآراء إذا كانت هيئة التحكيم مشكلة من أكثر من محكم.'),
                    ('4', 'يكون حكم التحكيم حجة على الخصوم وملزماً لهم.'),
                ]
            },
        ]
        
        for law_data in saudi_laws:
            law, created = Law.objects.get_or_create(
                title_ar=law_data['title_ar'],
                defaults={
                    'title_en': law_data['title_en'],
                    'category': law_data['category'],
                    'year': law_data['year'],
                    'import_status': 'completed',
                    'imported_by': admin,
                    'articles_count': len(law_data['articles']),
                }
            )
            
            if created:
                for article_num, article_text in law_data['articles']:
                    LawArticle.objects.create(
                        law=law,
                        article_number=article_num,
                        text_ar=article_text,
                        is_reviewed=True,
                        reviewed_by=admin,
                    )
                self.stdout.write(f'  Law: {law_data["title_ar"]}')
