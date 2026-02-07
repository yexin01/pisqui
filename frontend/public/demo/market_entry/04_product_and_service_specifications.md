# Product & Service Specifications — Kvalio B.V.

## Supplier Compliance and Audit Management Platform

---

## 1. Platform Architecture

Kvalio is a cloud-native, multi-tenant SaaS platform designed for mid-market manufacturers managing supplier compliance across quality, environmental, financial, and ESG dimensions.

### 1.1 Core Platform Components

**Supplier Portal (External-facing)**:
- Self-service supplier registration and onboarding
- Document upload with automated classification (ISO certificates, insurance policies, financial statements, ESG questionnaires)
- Supplier profile management (company info, contacts, certifications, compliance status)
- Communication hub for compliance requests and follow-ups
- Available in: Dutch, English (German in product roadmap H2 2026)

**Compliance Engine (Backend)**:
- Rule-based compliance validation against configurable requirement sets
- Document expiry tracking with automated renewal reminders (30/60/90 day alerts)
- Multi-standard compliance mapping (a single supplier can be evaluated against ISO 9001, FSSC 22000, REACH, CSRD simultaneously)
- Compliance gap identification and remediation workflow

**Risk Scoring Module**:
- Composite risk score: weighted average of financial health (Creditsafe/Graydon data), compliance status, delivery performance, and ESG indicators
- Financial health monitoring: automated quarterly credit score refresh
- Configurable risk thresholds and alert rules per client
- Risk trend analysis (12-month rolling risk trajectory per supplier)

**Audit Management Module (Add-on)**:
- Audit planning: calendar-based scheduling with audit type templates (ISO 19011 aligned)
- Audit execution: checklist-driven field audit tool (works offline on tablets)
- Findings management: categorized findings (Critical / Major / Minor / Observation), corrective action assignment, deadline tracking, evidence upload
- Audit reporting: automated audit summary generation, trend analysis across audit cycles

**Reporting & Analytics Dashboard**:
- CSRD Scope 3 supply chain disclosure reports (aligned with ESRS standards)
- CSDDD due diligence documentation templates
- ISO management review reports (supplier compliance summary for ISO audits)
- Custom report builder for internal governance needs
- Export: PDF, Excel, API

### 1.2 Technology Infrastructure

| Component        | Technology                          |
|------------------|-------------------------------------|
| **Backend**      | Python 3.11, Django 4.2, Celery     |
| **Database**     | PostgreSQL 15 (AWS RDS)             |
| **Frontend**     | React 18, TypeScript, Material UI   |
| **Hosting**      | AWS eu-west-1 (Ireland)             |
| **File Storage** | AWS S3 (encrypted at rest, AES-256) |
| **Search**       | Elasticsearch 8.x                   |
| **Document AI**  | AWS Textract + custom OCR pipeline  |
| **Authentication** | Auth0 (SSO support: SAML 2.0, OIDC) |
| **API**          | REST, OpenAPI 3.0 documented        |
| **Monitoring**   | Datadog (APM, logs, infrastructure) |

### 1.3 Integrations

**Currently Available** (Production):
| Integration        | Type      | Coverage              |
|--------------------|----------|-----------------------|
| SAP Business One   | ERP      | Supplier master, POs  |
| Exact Online       | ERP      | Supplier master, POs, invoices |
| MS Dynamics 365 BC | ERP      | Supplier master, POs  |
| Creditsafe         | Financial | Credit scores, company data (30+ countries incl. Sweden) |
| Graydon            | Financial | Credit scores, company data (NL, BE, UK only) |

**Not Available** (No Integration):
| System             | Type      | Relevance to Sweden   |
|--------------------|----------|-----------------------|
| IFS Applications   | ERP      | ~25% of Swedish mid-market |
| Visma Business     | ERP      | ~20% of Swedish mid-market |
| Fortnox            | ERP/Accounting | ~10% of Swedish SMBs |
| Monitor ERP        | ERP      | ~5% of Swedish mid-market |
| Bisnode/Dun & Bradstreet | Financial | Nordic financial data standard |

---

## 2. Security & Compliance

| Certification / Standard | Status           |
|--------------------------|------------------|
| SOC 2 Type I             | Certified (2024) |
| SOC 2 Type II            | In progress (expected Q2 2026) |
| ISO 27001                | Gap analysis complete; certification planned H2 2026 |
| GDPR                     | Compliant; DPA templates available |
| Data hosting location    | AWS eu-west-1 (Dublin, Ireland) |
| Encryption in transit    | TLS 1.3          |
| Encryption at rest       | AES-256          |
| Penetration testing      | Annual; last completed September 2025 (no critical findings) |
| Uptime SLA               | 99.5% (measured monthly) |

---

## 3. Adaptations Required for Swedish Market

Based on preliminary assessment, the following product and technical adaptations would be needed for Sweden:

### 3.1 Critical (Must-Have for Market Entry)

1. **IFS ERP Integration**: IFS is used by approximately 25% of Swedish mid-market manufacturers. Without IFS integration, Kvalio cannot demonstrate value to this segment. Estimated development effort: 8-12 weeks (2 engineers). Cost estimate: €80K-€120K.

2. **Visma ERP Integration**: Visma products are used by approximately 20% of Swedish mid-market. Similar effort to IFS. Cost estimate: €60K-€90K.

3. **Swedish Krona (SEK) Support**: Pricing, invoicing, and financial data display must support SEK. Currently EUR-only in billing and reporting. Estimated effort: 2-3 weeks. Cost: €15K-€20K.

4. **Bisnode/Dun & Bradstreet Integration**: Graydon does not cover Sweden. Bisnode (part of D&B) is the standard Nordic financial data provider. Integration needed for risk scoring module to function. Estimated effort: 3-4 weeks. Cost: €20K-€30K.

### 3.2 Important (Needed Within 6 Months of Entry)

5. **Swedish Language Support (Supplier Portal)**: While procurement teams at Swedish manufacturers typically operate in English internally, the supplier-facing portal should support Swedish for smaller Swedish suppliers who may not be English-proficient. Estimated effort: 4-6 weeks (translation + UI adaptation). Cost: €25K-€35K.

6. **Swedish Regulatory Templates**: Pre-configured compliance requirement templates for Swedish-specific regulations (Miljöbalken environmental compliance, Arbetsmiljöverket workplace safety for supplier facilities, Livsmedelsverket food safety requirements). Estimated effort: 3-4 weeks (requires Swedish regulatory expertise). Cost: €20K-€30K.

7. **Fortnox and Monitor ERP Integrations**: Cover the remaining ~15% of the Swedish mid-market. Lower priority than IFS and Visma. Estimated effort: 6-8 weeks total. Cost: €40K-€60K.

### 3.3 Nice-to-Have (12+ Month Horizon)

8. **Swedish BankID Authentication**: Some Swedish companies prefer BankID for identity verification. Low priority for initial entry.

9. **Collective Bargaining Agreement (CBA) Compliance Tracking**: Swedish supply chain compliance includes labor standards governed by CBAs between unions (IF Metall, Unionen) and employer organizations (Teknikföretagen). This is a unique Swedish requirement not present in the Dutch product. Building a CBA compliance module would be a differentiation opportunity but requires deep local expertise.

### 3.4 Total Estimated Adaptation Cost

| Priority     | Items | Estimated Cost Range |
|--------------|-------|---------------------|
| Critical     | 4     | €175K-€260K         |
| Important    | 3     | €85K-€125K          |
| Nice-to-Have | 2     | €30K-€50K           |
| **Total**    | **9** | **€290K-€435K**     |

**Key concern**: The critical adaptations alone (€175K-€260K) represent 50-74% of the total €350K Sweden entry budget. This leaves very limited budget for sales, marketing, travel, and operational costs.

---

## 4. Implementation Model

### Standard Onboarding Process (Netherlands)

| Phase                    | Duration    | Activities                                   |
|--------------------------|-------------|----------------------------------------------|
| **Kickoff & Configuration** | 2 weeks  | Requirements gathering, compliance rule setup, ERP connection |
| **Supplier Data Migration**  | 2-3 weeks | Import existing supplier data, map to Kvalio structure |
| **Supplier Portal Launch**   | 1-2 weeks | Invite suppliers to portal, document upload campaign |
| **Training**                 | 1 week    | Procurement team training, admin training    |
| **Go-Live & Stabilization**  | 2-4 weeks | Monitoring, issue resolution, optimization   |
| **Total**                    | **8-12 weeks** |                                          |

### Swedish Market Considerations

- Onboarding would need to be conducted remotely (no local team) or with travel from Rotterdam
- ERP integration for IFS/Visma would need to be developed and tested before first Swedish client can be fully onboarded
- Supplier portal in English only (initially) may create friction for Swedish suppliers
- Customer success support across CET+1 timezone (minor issue; Sweden is CET)

---

## 5. Product Roadmap (2026)

| Quarter | Feature                                      | Priority   | Relevance to Sweden |
|---------|----------------------------------------------|------------|---------------------|
| Q1 2026 | SOC 2 Type II completion                     | High       | Moderate            |
| Q1 2026 | CSDDD due diligence workflow module          | High       | High                |
| Q2 2026 | German language support                      | High       | Low                 |
| Q2 2026 | SAP S/4HANA integration                      | High       | Moderate            |
| Q3 2026 | Enhanced CSRD Scope 3 reporting              | High       | High                |
| Q3 2026 | AI-powered document classification (ML upgrade) | Medium  | Moderate            |
| Q4 2026 | Supplier self-assessment automation          | Medium     | Moderate            |
| Q4 2026 | Multi-site portfolio management              | Medium     | Low                 |

**Observation**: The 2026 roadmap is primarily oriented toward Dutch market deepening and German expansion preparation. Swedish-specific features (IFS/Visma integration, Swedish language, SEK support, Bisnode integration) are not on the current roadmap and would need to be prioritized at the expense of other planned features.
