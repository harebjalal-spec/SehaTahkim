# SehaTahkim Architecture

## System Overview

SehaTahkim is a bilingual (Arabic/English) healthcare dispute resolution platform built for the Saudi Arabian legal context. It supports two resolution paths — legal consultation and formal arbitration — with AI-assisted legal analysis, role-based access control, and compliance with Saudi Arbitration Law and PDPL data protection requirements.

## Module Structure

- **accounts/**: User management, RBAC (6 roles), audit logging, Google OAuth, PDPL-compliant data retention and deletion
- **cases/**: Case management, workflow engine (state machine), evidence handling, document scanning
- **legal_library/**: Legal documents, law articles, chunked content for RAG, helpful links, case–law linking
- **ai_module/**: AI analysis service (rule-based + optional LLM), RAG retrieval, FAISS indexing, prohibited-words filter
- **messaging/**: Case messaging between parties, notification system
- **evaluation/**: SUS (System Usability Scale) surveys, performance metrics

## RAG Flow

1. Legal documents and law articles are chunked and stored in the database (`LegalChunk`, `LawArticle`)
2. `build_legal_index` management command creates TF-IDF vectors using scikit-learn's `TfidfVectorizer`
3. Vectors are L2-normalised and indexed in a FAISS `IndexFlatIP` for inner-product (cosine) similarity search
4. Index files stored at `var/indices/` (`legal.faiss`, `legal_meta.json`, `tfidf_vectorizer.pkl`)
5. At query time, case narrative + evidence text is vectorized and searched against the index
6. Top-K results are returned with citations (`ref_id`, `chunk_id`, `title`, `source`)
7. All AI output includes a mandatory legal disclaimer (Arabic + English)
8. AI cannot generate awards, binding decisions, or judicial opinions — a prohibited-words filter enforces this

## Workflow State Machine

### Legal Consultation Path (8 states)

CON_DRAFT → CON_SUBMITTED → CON_DOCUMENTS → CON_AI_ANALYSIS → CON_LAWYER_REVIEW → CON_OPINION_READY → CON_DELIVERED → CON_CLOSED

### Formal Arbitration Path (19 states)

ARB_DRAFT → ARB_AGREEMENT → ARB_ARBITRABILITY → ARB_ARBITRATOR_APPOINT → ARB_ARBITRATOR_ACCEPT → ARB_CONFLICT_DISCLOSURE → ARB_FILE_BUILD → ARB_PROCEDURAL_ORDER → ARB_SUBMISSIONS → ARB_EXPERT_APPOINT → ARB_EXPERT_REPORT → ARB_HEARING_SCHEDULE → ARB_HEARING → ARB_CLOSING_SUBMISSIONS → ARB_DELIBERATION → ARB_AWARD_DRAFT → ARB_AWARD_SIGNATURE → ARB_COURT_DEPOSIT → ARB_CLOSED

### Hard Blocks (Saudi Arbitration Law)

1. No arbitration without uploaded agreement (`ArbitrationAgreementRequiredError`)
2. No AI-generated awards — prohibited words filter removes award/judgment language
3. No award without human arbitrator signature (`AwardSignatureRequiredError`)
4. Medical expertise through human experts only (`ExpertOnlyRestriction`)

### Transition Enforcement

- `WorkflowService` validates every transition against allowed transitions and role permissions
- Role-based permissions checked per transition via `WorkflowTransition.allowed_roles`
- `AuditLog` record created for every state change
- `CaseStatusHistory` tracks the full transition timeline

## Security Controls

- Role-based access control (6 roles with per-view decorators)
- Audit logging for all sensitive actions (`AuditLog` model + `AuditLogMiddleware`)
- PDPL-compliant data retention with configurable retention period (`DATA_RETENTION_DAYS`)
- Session-based and JWT authentication (via `djangorestframework-simplejwt`)
- CSRF protection enabled
- Prohibited words filter for AI output (Arabic + English)
- File upload validation (type + size limits)
- Secure cookie settings in production

## Roles

| Role | Access |
|------|--------|
| System Admin | Full system access, user management, data retention settings |
| Admin | Case review, assign arbitrators, manage legal library |
| Arbitrator | Manage proceedings, draft and sign awards |
| Lawyer | Build case files, request AI legal analysis, review opinions |
| Expert | Upload technical/medical reports (expert-only restriction) |
| Client | Submit cases, upload evidence, view decisions |
