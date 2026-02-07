# Kvalio B.V. — Company Brief

## Executive Overview

Kvalio B.V. is a Rotterdam-based B2B SaaS company providing supplier compliance and audit management software to mid-market manufacturers. Founded in March 2022 by CEO Pieter van den Berg and CTO Mariana Sousa, the company has established itself as a credible player in the Dutch supplier management market, serving manufacturers who need to comply with increasingly stringent regulatory requirements around supply chain transparency, quality assurance, and ESG reporting.

### Key Facts

| Metric                  | Value                                      |
|-------------------------|--------------------------------------------|
| **Legal Name**          | Kvalio B.V.                                |
| **Founded**             | March 2022, Rotterdam, Netherlands         |
| **CEO**                 | Pieter van den Berg                        |
| **CTO**                 | Mariana Sousa                              |
| **Employees**           | 22 (8 engineering, 5 sales/CS, 4 product, 3 ops, 2 founders) |
| **Annual Recurring Revenue** | €780K (December 2025)                 |
| **Net Dollar Retention**| 115%                                       |
| **Gross Margin**        | 78%                                        |
| **Total Funding**       | €3.1M (pre-seed + seed)                   |
| **Monthly Burn Rate**   | ~€180K                                     |
| **Runway**              | ~14 months (at current burn)               |
| **Paying Clients**      | 43                                         |
| **HQ**                  | Wilhelminakade 173, 3072 AP Rotterdam      |

---

## Core Business

### The Problem We Solve

European mid-market manufacturers (€20M-€500M revenue) manage supplier relationships through fragmented, manual processes. A typical mid-market Dutch manufacturer works with 80-150 active suppliers and must ensure each one complies with:

- Quality management standards (ISO 9001, IATF 16949, FSSC 22000)
- Environmental regulations (ISO 14001, REACH, RoHS)
- Financial health requirements (creditworthiness, insurance coverage)
- ESG disclosures (CSRD Scope 3 reporting, CSDDD due diligence)
- Industry-specific certifications (food safety, chemical handling, machinery directives)

In practice, this means procurement teams spend 30-40% of their time on administrative compliance work: chasing expired certifications, collecting documents via email, scheduling audits, and generating reports for internal governance and external regulators.

### Our Product

Kvalio provides a cloud-based platform (SaaS) that automates supplier compliance management:

1. **Supplier Onboarding Portal**: Self-service portal where suppliers upload required documents (certifications, insurance policies, financial statements, ESG questionnaires). Automated document extraction and validation using OCR and rule-based checks.

2. **Continuous Compliance Monitoring**: Automated tracking of document expiry dates, certification renewal cycles, and regulatory changes. Proactive alerts to procurement teams when suppliers fall out of compliance.

3. **Risk Scoring Engine**: Composite supplier risk score based on financial health (integrated with Creditsafe and Graydon data), compliance status, delivery performance data, and ESG ratings. Configurable weighting per client's risk appetite.

4. **Audit Management Module**: Plan, schedule, execute, and track supplier audits. Standardized audit templates aligned with ISO 19011. Findings tracking with corrective action workflows and follow-up scheduling.

5. **Regulatory Reporting Dashboard**: Pre-built reports for CSRD Scope 3 supply chain disclosures, CSDDD due diligence documentation, and ISO/industry-specific compliance summaries. Exportable for auditor review.

### Technology Stack

- **Backend**: Python (Django), PostgreSQL, hosted on AWS (eu-west-1, Ireland)
- **Frontend**: React, TypeScript
- **Integrations**: REST APIs for ERP connectivity (certified integrations with SAP Business One, Exact Online, Microsoft Dynamics 365 Business Central). Creditsafe API for financial data. Document AI pipeline for OCR.
- **Security**: SOC 2 Type I certified (Type II in progress), GDPR compliant, ISO 27001 gap analysis completed (certification planned H2 2026)

---

## Revenue Model

### Pricing Structure (Netherlands)

Kvalio uses a per-supplier-monitored pricing model with a platform fee:

| Component               | Pricing                          |
|--------------------------|----------------------------------|
| **Platform Fee**         | €350/month (base access)         |
| **Per Supplier Monitored** | €18/supplier/month             |
| **Audit Module**         | €150/month add-on               |
| **Premium Integrations** | €100/month per ERP connector    |

### Typical Dutch Client Economics

| Metric                         | Value           |
|--------------------------------|-----------------|
| **Average # suppliers monitored** | 95            |
| **Average ACV**                | €18,200         |
| **Median ACV**                 | €16,500         |
| **Highest ACV**                | €42,000 (enterprise client, 210 suppliers) |
| **Lowest ACV**                 | €8,400 (small manufacturer, 40 suppliers) |
| **Average contract length**    | 24 months       |
| **Monthly churn (logo)**       | 1.8%            |
| **Net dollar retention**       | 115%            |

### Revenue Trajectory

| Quarter    | ARR (€K) | QoQ Growth | Paying Clients |
|------------|----------|------------|----------------|
| Q1 2023    | 85       | --         | 5              |
| Q2 2023    | 140      | +65%       | 9              |
| Q3 2023    | 215      | +54%       | 14             |
| Q4 2023    | 310      | +44%       | 20             |
| Q1 2024    | 395      | +27%       | 25             |
| Q2 2024    | 470      | +19%       | 29             |
| Q3 2024    | 545      | +16%       | 33             |
| Q4 2024    | 610      | +12%       | 36             |
| Q1 2025    | 660      | +8%        | 38             |
| Q2 2025    | 700      | +6%        | 40             |
| Q3 2025    | 740      | +6%        | 42             |
| Q4 2025    | 780      | +5%        | 43             |

---

## Team & Capabilities

### Leadership

- **Pieter van den Berg, CEO & Co-founder**: 8 years at Unilever as Procurement Category Manager (Rotterdam and Hamburg), responsible for supplier qualification processes across 400+ suppliers. MBA from Rotterdam School of Management (RSM Erasmus). Deep network in Dutch manufacturing procurement circles through FME (Dutch employers' organization for the technology industry) and NEVI (Dutch Association for Purchasing Management). Age 36.

- **Mariana Sousa, CTO & Co-founder**: Portuguese, 6 years as Senior Software Engineer and then Engineering Lead at Exact Software (Dutch ERP vendor). Expert in ERP integration architectures and Dutch mid-market software deployment. MSc Computer Science from TU Delft. Age 33.

- **Willem de Groot, VP Sales**: Joined January 2024. Previously Account Executive at Coupa Software (3 years, Benelux territory) and before that at Jaggaer (2 years). Strong knowledge of procurement software landscape. Manages all sales directly; no SDR team. Age 31.

- **Anika Patel, Head of Customer Success**: Joined June 2024. Previously at Fixico (Dutch B2B marketplace) in CS roles. Manages onboarding and retention for all 43 clients. Age 29.

### Team Composition

| Function       | Headcount | Key Skills                                    |
|----------------|-----------|-----------------------------------------------|
| Engineering    | 8         | Python/Django, React, AWS, integrations       |
| Sales          | 3         | VP Sales + 2 AEs (Netherlands-focused)        |
| Customer Success | 2       | Head of CS + 1 CS Manager                     |
| Product        | 4         | 1 PM, 1 Designer, 2 Product Analysts          |
| Operations     | 3         | Finance, legal, office management             |
| Founders       | 2         | CEO (commercial), CTO (technical)             |
| **Total**      | **22**    |                                               |

### Notable Gaps

- No international experience on the team. All employees are Netherlands-based. One team member (CTO) has lived abroad (Portugal and Netherlands) but has no Nordic market experience.
- No dedicated marketing function. Growth has been driven by CEO's personal network and VP Sales' outbound efforts.
- No dedicated data/analytics or ML team. Risk scoring engine uses configurable rule-based logic, not machine learning.

---

## Client Base

### Client Segmentation

| Segment                    | Clients | Avg ACV  | % of ARR |
|----------------------------|---------|----------|----------|
| Food & Beverage Mfg        | 18      | €19,500  | 45%      |
| Specialty Chemicals         | 12      | €20,100  | 31%      |
| Industrial Equipment        | 8       | €14,200  | 15%      |
| Other (packaging, textiles) | 5       | €14,000  | 9%       |

### Client Concentration

Top 5 clients represent 34% of total ARR:

| Client (anonymized)         | Industry           | ACV     | Suppliers Monitored |
|-----------------------------|--------------------|---------|---------------------|
| Client A -- dairy processor  | Food & Bev         | €42,000 | 210                 |
| Client B -- coating chemicals| Chemicals          | €36,000 | 180                 |
| Client C -- food ingredients | Food & Bev         | €32,000 | 165                 |
| Client D -- packaging mfg   | Industrial         | €28,500 | 140                 |
| Client E -- agri-chemicals   | Chemicals          | €26,000 | 130                 |

### How Clients Find Kvalio

| Channel                          | % of New Clients (2025) |
|----------------------------------|------------------------|
| CEO personal network / referrals | 35%                    |
| NEVI / FME events and workshops  | 25%                    |
| Outbound (VP Sales, cold email)  | 20%                    |
| Inbound (website, content)       | 12%                    |
| Partner referrals (Exact Online) | 8%                     |

---

## Current Market Position (Netherlands)

### Addressable Market

The Dutch mid-market manufacturing sector (companies with €20M-€500M revenue) comprises approximately 2,800 companies. Of these, approximately 1,400 are in sectors with high supplier compliance requirements (food, chemicals, pharma, automotive supply chain). We estimate the Netherlands TAM for supplier compliance SaaS at €25M-€35M ARR.

With 43 clients and €780K ARR, we represent approximately 2-3% market penetration.

### Competitive Position in the Netherlands

**Strengths**:
- Purpose-built for mid-market (not over-engineered like enterprise tools, not under-powered like generic tools)
- Strong product-market fit evidenced by 115% NDR and organic referrals
- Deep Dutch manufacturing network (CEO's Unilever background, NEVI/FME relationships)
- Certified ERP integrations (Exact Online is used by ~60% of Dutch mid-market manufacturers)

**Weaknesses**:
- Small team, limited capacity to serve more than one market simultaneously
- No marketing engine -- growth is relationship-driven
- Product features are specifically tuned for Dutch regulatory context (REACH enforcement via Dutch RIVM agency, KvK extracts integration, Dutch-specific labor compliance modules for temporary workers)
- Limited brand recognition outside direct network

---

## Why We Are Considering Sweden as the First International Market

1. **Regulatory tailwind**: CSRD and CSDDD create EU-wide demand for supply chain compliance tooling. Sweden has the same regulatory requirements as the Netherlands.

2. **Market signal**: At the Procura+ Conference in Amsterdam (September 2025), our CEO had a 30-minute conversation with Erik Lindqvist, Head of Procurement at Scandia Maskin AB (a Swedish mid-market industrial equipment manufacturer, ~€80M revenue). Lindqvist expressed frustration with their current supplier management process and requested a product demo. The demo was conducted in October 2025 via video call. Lindqvist described the product as "interesting" and said he would "discuss it with his team." No follow-up communication has occurred since November 2025.

3. **Investor pressure**: Our lead investor, Frontline Ventures, has explicitly stated that demonstrating international scalability is a prerequisite for leading or supporting our Series A round. Their partner suggested Sweden as "the obvious first Nordic market" given English proficiency and digital maturity.

4. **Perceived cultural proximity**: Sweden is English-speaking in business contexts, has high digital adoption, and is within the EU. The team perceives it as a "low-friction" expansion target compared to Germany (complex, large) or France (language barrier).

5. **Stepping stone thesis**: If Sweden works, it opens the door to Norway, Denmark, and Finland -- a combined Nordic market that the team estimates at 10x the Netherlands.

---

## Current International Readiness

| Dimension                  | Status                                    |
|----------------------------|-------------------------------------------|
| Product localization (Swedish) | Not started. English-only UI available. |
| Swedish regulatory mapping | Not completed. Assumption: "same as NL because EU." |
| Swedish ERP integrations   | None. No integration with IFS, Visma, or Fortnox. |
| Swedish financial data provider | Creditsafe covers Sweden. Graydon does not. |
| Swedish market research    | Commissioned external report (see file 02). |
| Local team / presence      | None. No one on the team speaks Swedish. |
| Swedish reference clients  | None. One warm lead (Scandia Maskin, status: informal). |
| Budget allocated           | €350K from existing runway, approved by board. |
