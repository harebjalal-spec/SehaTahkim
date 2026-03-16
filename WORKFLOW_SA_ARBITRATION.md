# Saudi Arbitration Law Compliant Workflow Specification
# مواصفات سير العمل المتوافق مع نظام التحكيم السعودي

## Overview | نظرة عامة

This document defines the workflow specification for SehaTahkim platform, designed to be fully compliant with Saudi Arbitration Law and regulations. The platform operates under a licensed lawyer and arbitrator office.

هذه الوثيقة تحدد مواصفات سير العمل لمنصة صحة تحكيم، المصممة لتكون متوافقة تماماً مع نظام التحكيم السعودي ولوائحه. المنصة تعمل تحت إشراف مكتب محاماة وتحكيم مرخص.

---

## Legal Constraints | القيود النظامية

### 1. Arbitration Agreement Requirement | اشتراط اتفاق التحكيم
- Arbitration cannot begin without a written arbitration agreement uploaded to the case
- لا يبدأ التحكيم إلا باتفاق تحكيم مكتوب ومرفوع داخل القضية

### 2. Arbitrability | قابلية النزاع للتحكيم
- Disputes must be eligible for arbitration (matters where settlement is permitted)
- Matters against public order are prohibited
- يجب أن يكون النزاع قابلاً للتحكيم (ما يجوز فيه الصلح)
- ممنوع ما يخالف النظام العام

### 3. Separation of Paths | فصل المسارات
- Legal consultation path is separate from arbitration path
- No mixing in screens, permissions, or records
- مسار الاستشارة القانونية منفصل عن مسار التحكيم
- لا خلط في الشاشات أو الصلاحيات أو السجلات

### 4. Human-Only Decisions | القرارات البشرية فقط
- Arbitration awards can only be issued by human arbitrators
- Requires explicit human signature
- AI cannot write or suggest award text
- القرار التحكيمي لا يصدر إلا من المحكم البشري
- يتطلب توقيع بشري صريح
- الذكاء الاصطناعي لا يكتب ولا يقترح منطوق حكم

### 5. Medical Expertise | الخبرة الطبية
- Medical expertise is through human experts only
- AI cannot determine medical error, direct cause, or standard of care
- الخبرة الطبية تكون عبر خبير بشري فقط
- الذكاء الاصطناعي لا يقرر خطأ طبي ولا سبب مباشر ولا معيار رعاية

---

## Two Workflow Paths | مساران للعمل

### Path A: Legal Consultation | مسار الاستشارة القانونية

**Purpose:** Non-binding legal opinions without arbitration agreement
**الغرض:** رأي قانوني غير ملزم بدون اتفاق تحكيم

| State | Name (EN) | Name (AR) | Allowed Roles | Required Fields | Next States |
|-------|-----------|-----------|---------------|-----------------|-------------|
| CON_DRAFT | Consultation Draft | مسودة استشارة | client, lawyer | - | CON_SUBMITTED |
| CON_SUBMITTED | Consultation Submitted | استشارة مقدمة | client | consent_given | CON_DOCUMENTS |
| CON_DOCUMENTS | Documents Upload | رفع المستندات | client, lawyer | - | CON_AI_ANALYSIS |
| CON_AI_ANALYSIS | AI Legal Analysis | تحليل قانوني بالذكاء الاصطناعي | lawyer | - | CON_LAWYER_REVIEW |
| CON_LAWYER_REVIEW | Lawyer Review | مراجعة المحامي | lawyer | - | CON_OPINION_READY |
| CON_OPINION_READY | Legal Opinion Ready | الرأي القانوني جاهز | lawyer | legal_opinion_text | CON_DELIVERED |
| CON_DELIVERED | Opinion Delivered | تم تسليم الرأي | lawyer, client | delivery_date | CON_CLOSED |
| CON_CLOSED | Consultation Closed | الاستشارة مغلقة | admin | - | - |

### Path B: Formal Arbitration | مسار التحكيم الرسمي

**Purpose:** Formal arbitration proceedings with binding awards
**الغرض:** إجراءات تحكيم رسمية مع أحكام ملزمة

| State | Name (EN) | Name (AR) | Allowed Roles | Required Fields | Next States |
|-------|-----------|-----------|---------------|-----------------|-------------|
| ARB_DRAFT | Arbitration Draft | مسودة تحكيم | client, lawyer | - | ARB_AGREEMENT |
| ARB_AGREEMENT | Upload Arbitration Agreement | رفع اتفاق التحكيم | client, lawyer | arbitration_agreement_uploaded, arbitration_agreement_file_id | ARB_ARBITRABILITY |
| ARB_ARBITRABILITY | Arbitrability Check | فحص قابلية التحكيم | admin | arbitrability_confirmed, arbitration_scope_text | ARB_ARBITRATOR_APPOINT |
| ARB_ARBITRATOR_APPOINT | Arbitrator Appointment | تعيين المحكم | admin | arbitrator_id | ARB_ARBITRATOR_ACCEPT |
| ARB_ARBITRATOR_ACCEPT | Arbitrator Acceptance | قبول المحكم | arbitrator | arbitrator_acceptance_signed | ARB_CONFLICT_DISCLOSURE |
| ARB_CONFLICT_DISCLOSURE | Conflict Disclosure | الإفصاح عن تعارض المصالح | arbitrator | conflict_disclosure_signed | ARB_FILE_BUILD |
| ARB_FILE_BUILD | Case File Building | بناء ملف القضية | lawyer, parties | - | ARB_PROCEDURAL_ORDER |
| ARB_PROCEDURAL_ORDER | Procedural Order | الأمر الإجرائي | arbitrator | procedural_order_issued | ARB_SUBMISSIONS |
| ARB_SUBMISSIONS | Submissions Exchange | تبادل المذكرات | lawyer, parties | - | ARB_EXPERT_APPOINT |
| ARB_EXPERT_APPOINT | Expert Appointment | تعيين الخبير | arbitrator | - | ARB_EXPERT_REPORT |
| ARB_EXPERT_REPORT | Expert Report | تقرير الخبير | expert | expert_report_file_id | ARB_HEARING_SCHEDULE |
| ARB_HEARING_SCHEDULE | Hearing Scheduling | جدولة الجلسة | arbitrator | hearing_date | ARB_HEARING |
| ARB_HEARING | Hearing Session | انعقاد الجلسة | arbitrator, lawyer, parties | hearing_minutes | ARB_CLOSING_SUBMISSIONS |
| ARB_CLOSING_SUBMISSIONS | Closing Submissions | المذكرات الختامية | lawyer, parties | - | ARB_DELIBERATION |
| ARB_DELIBERATION | Deliberation | المداولة | arbitrator | - | ARB_AWARD_DRAFT |
| ARB_AWARD_DRAFT | Award Drafting | صياغة الحكم | arbitrator | award_text (human only) | ARB_AWARD_SIGNATURE |
| ARB_AWARD_SIGNATURE | Award Signature | توقيع الحكم | arbitrator | award_signed_by_arbitrator | ARB_COURT_DEPOSIT |
| ARB_COURT_DEPOSIT | Court Deposit Package | ملف الإيداع بالمحكمة | admin | court_deposit_package_ready | ARB_CLOSED |
| ARB_CLOSED | Arbitration Closed | التحكيم مغلق | admin | - | - |

---

## Role-Based Access Control (RBAC) | التحكم بالصلاحيات

### Lawyer | المحامي
- Can build case files
- Can upload documents
- Can create legal memoranda
- Can request AI legal analysis
- Cannot issue arbitration awards
- يمكنه بناء ملفات القضايا
- يمكنه رفع المستندات
- يمكنه إنشاء مذكرات قانونية
- يمكنه طلب تحليل AI قانوني
- لا يمكنه إصدار أحكام تحكيم

### Arbitrator | المحكم
- Can manage proceedings
- Can appoint experts
- Can schedule hearings
- Can issue procedural orders
- Can draft and sign awards (human only)
- يمكنه إدارة الإجراءات
- يمكنه تعيين خبراء
- يمكنه جدولة جلسات
- يمكنه إصدار أوامر إجرائية
- يمكنه صياغة وتوقيع الأحكام (بشري فقط)

### Expert | الخبير
- Can upload technical reports only
- Cannot access other case information
- يمكنه رفع تقارير فنية فقط
- لا يمكنه الاطلاع على معلومات أخرى

### Parties (Claimant/Respondent) | الأطراف
- Can upload documents
- Can view case information
- Can respond to submissions
- Can attend hearings
- يمكنهم رفع مستندات
- يمكنهم الاطلاع على معلومات القضية
- يمكنهم الرد على المذكرات
- يمكنهم حضور الجلسات

### Admin | المسؤول
- Technical administrative role only
- Cannot access case content without documented permission
- Cannot distribute cases without logged reason
- دور إداري تقني فقط
- لا يطلع على محتوى القضايا إلا بإذن موثق
- لا يوزع القضايا دون سجل سبب

---

## AI Restrictions | قيود الذكاء الاصطناعي

### Permitted | مسموح
- Legal Analysis Summary only
- ملخص التحليل القانوني فقط

### Mandatory Disclaimer | إخلاء المسؤولية الإلزامي
Every AI output must include:

**English:**
> "This is advisory legal analysis only. It does not constitute an arbitration award, judicial opinion, or binding legal effect. Final decisions rest with the licensed lawyer or arbitrator."

**Arabic:**
> "هذا تحليل قانوني استرشادي غير ملزم. لا يمثل حكماً تحكيمياً ولا رأياً قضائياً ولا يترتب عليه أثر ملزم. القرار النهائي للمحامي أو المحكم المرخص."

### Prohibited Words Filter | فلتر الكلمات الممنوعة
AI output must not contain:
- حكم، قرار ملزم، إدانة، نحكم، نقرر، ملزم، واجب النفاذ
- award, binding decision, convict, we rule, we decide, binding, enforceable

### Legal Reference Requirement | اشتراط المرجع النظامي
- Every AI conclusion must reference a specific law article or regulation
- No summary without legal citation
- كل خلاصة يجب أن ترتبط بمادة نظامية أو نص نظامي
- لا خلاصة بلا مرجع

---

## Hard Blocks | المنع التقني

1. **No transition to arbitration path without uploaded arbitration agreement**
   - لا انتقال إلى مسار التحكيم بدون رفع اتفاق تحكيم

2. **No AI-generated award text**
   - لا نص حكم يولده الذكاء الاصطناعي

3. **No award issuance without human arbitrator signature**
   - لا إصدار حكم بدون توقيع المحكم البشري

---

## Required Database Fields | الحقول المطلوبة في قاعدة البيانات

| Field | Type | Description (EN) | Description (AR) |
|-------|------|------------------|------------------|
| case_type | enum | consultation, arbitration | نوع القضية |
| arbitration_agreement_uploaded | boolean | Agreement uploaded flag | علامة رفع الاتفاق |
| arbitration_agreement_file_id | FK | Reference to agreement file | مرجع ملف الاتفاق |
| arbitration_agreement_date | date | Date of agreement | تاريخ الاتفاق |
| arbitration_scope_text | text | Scope of arbitration | نطاق التحكيم |
| arbitrability_confirmed | boolean | Arbitrability check passed | تأكيد قابلية التحكيم |
| seat_place | string | Place of arbitration | مكان التحكيم |
| arbitration_language | string | Language of arbitration | لغة التحكيم |
| arbitrator_acceptance_signed | boolean | Arbitrator acceptance | قبول المحكم |
| conflict_disclosure_signed | boolean | Conflict disclosure | الإفصاح عن التعارض |
| award_text | text | Human-written award | نص الحكم (بشري) |
| award_signed_by_arbitrator | boolean | Award signed | توقيع الحكم |
| award_signature_date | datetime | Signature date | تاريخ التوقيع |

---

## Audit Log Requirements | متطلبات سجل التدقيق

Every state transition must log:
- User ID
- Timestamp
- From state
- To state
- Reason (if applicable)
- IP address

كل انتقال حالة يجب أن يسجل:
- معرف المستخدم
- الطابع الزمني
- الحالة السابقة
- الحالة الجديدة
- السبب (إن وجد)
- عنوان IP

---

## Version History | سجل الإصدارات

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-01-04 | System | Initial specification |
