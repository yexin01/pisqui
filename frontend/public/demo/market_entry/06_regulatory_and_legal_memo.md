# Regulatory & Legal Memorandum — Swedish Market Entry

## Prepared by: Van Doorne N.V. (Amsterdam) in consultation with Setterwalls Advokatbyrå (Stockholm)
## Date: December 2025
## Classification: Confidential — Attorney-Client Privilege

---

## 1. Corporate Structure

### Recommended Entity Options

Two viable options for establishing a Swedish legal presence:

#### Option A: Swedish Branch Office (Filial)

A filial is a registered branch of the Dutch parent company (Kvalio B.V.) operating in Sweden. It is not a separate legal entity.

| Aspect                    | Detail                                     |
|---------------------------|--------------------------------------------|
| **Registration**          | Bolagsverket (Swedish Companies Registration Office) |
| **Separate legal entity** | No (branch of Kvalio B.V.)                |
| **Liability**             | Parent company has unlimited liability     |
| **Swedish tax resident**  | Yes, for Swedish-source income             |
| **Required capital**      | None                                       |
| **Timeline to register**  | 2-4 weeks                                  |
| **Estimated cost**        | €3K-€5K                                   |
| **Annual compliance**     | Swedish annual report, tax return          |

#### Option B: Swedish Subsidiary (Aktiebolag — AB)

An AB is an independent Swedish limited liability company, wholly owned by Kvalio B.V.

| Aspect                    | Detail                                     |
|---------------------------|--------------------------------------------|
| **Registration**          | Bolagsverket                               |
| **Separate legal entity** | Yes                                        |
| **Liability**             | Limited to share capital (min SEK 25,000 / ~€2,200) |
| **Swedish tax resident**  | Yes                                        |
| **Required capital**      | SEK 25,000 minimum share capital           |
| **Timeline to register**  | 3-6 weeks                                  |
| **Estimated cost**        | €6K-€10K                                  |
| **Annual compliance**     | Full Swedish annual report, tax return, auditor (if thresholds exceeded) |

### Recommendation

For an initial "bounded experiment" with limited headcount and revenue expectations, **Option A (filial)** is more practical and cost-effective. If the Sweden entry scales beyond Year 1 and local hiring exceeds 2-3 people, conversion to an AB is advisable for liability protection and local credibility.

---

## 2. Tax Structure

### Corporate Taxation

- **Swedish corporate tax rate**: 20.6% (applicable to Swedish-source profits)
- **Dutch-Swedish tax treaty**: In force. Eliminates double taxation. Branch profits taxed in Sweden; dividends from AB subsidiary may qualify for participation exemption in Netherlands.
- **Transfer pricing**: Intercompany transactions (e.g., software licensing fees from Kvalio AB/filial to Kvalio B.V.) must comply with arm's-length principle. Swedish Tax Agency (Skatteverket) is active in TP enforcement. Documentation requirements apply.

### VAT (Moms)

- **Standard VAT rate**: 25%
- **B2B SaaS services**: Reverse-charge mechanism applies for cross-border B2B sales between EU member states. If Kvalio sells to Swedish companies from the Netherlands (no Swedish entity), the Swedish customer self-assesses VAT.
- **If Swedish entity established**: Kvalio's Swedish entity charges 25% moms on Swedish sales. Input VAT on Swedish expenses is recoverable.
- **Registration**: VAT registration with Skatteverket is mandatory if establishing a filial or AB.

### F-skatt (Tax Registration for Business)

Any entity conducting business in Sweden must hold an F-skatt registration. This is a prerequisite for Swedish companies to engage Kvalio without withholding tax obligations. Registration is straightforward.

---

## 3. Employment Law

Swedish employment law is governed by the Employment Protection Act (Lagen om anställningsskydd, LAS) and numerous collective bargaining agreements (kollektivavtal).

### Key Provisions

| Aspect                        | Swedish Law                                |
|-------------------------------|--------------------------------------------|
| **Probation period**          | Maximum 6 months                           |
| **Notice period (employer)**  | 1-6 months depending on length of service  |
| **Termination grounds**       | "Objective grounds" (saklig grund) required after probation. Two categories: personal reasons (personliga skäl) or redundancy (arbetsbrist) |
| **Severance**                 | Not legally mandated, but common in practice (1-12 months salary) |
| **Paid vacation**             | Minimum 25 days per year                   |
| **Employer social security contributions** | 31.42% of gross salary (arbetsgivaravgifter) |
| **Collective bargaining**     | Not mandatory but strongly normative. ~90% of Swedish workers are covered by CBAs. |
| **Works council**             | Not applicable (Swedish model uses union representation instead) |

### Implications for Kvalio

- **Near-term (Year 1)**: Kvalio plans no Swedish employees. SDR work via freelance contractor. No employment law obligations.
- **Contractor risk**: Sweden has strict rules distinguishing employees from contractors. A full-time, long-term contractor relationship (>6 months, exclusive, supervised) risks reclassification as employment. The SDR contractor arrangement should be structured carefully.
- **Future hiring**: If Kvalio hires locally post-Year 1, it should expect employer costs of ~31.42% on top of gross salary, plus 25 vacation days. A Sales Manager in Stockholm (gross salary SEK 55,000-65,000/month, ~€4,800-€5,700/month) costs approximately €6,300-€7,500/month fully loaded.

---

## 4. Data Protection

Sweden's data protection is governed by GDPR (directly applicable as EU regulation) and the Swedish supplementary Data Protection Act (Dataskyddslag 2018:218).

### Key Considerations for Kvalio

1. **Data Processing Agreement (DPA)**: Kvalio already has GDPR-compliant DPA templates. These require minor adaptation for Swedish-specific provisions (reference to Swedish DPA supervisory authority, Integritetsskyddsmyndigheten — IMY).

2. **Data hosting**: Kvalio's AWS eu-west-1 (Ireland) hosting is GDPR-compliant. Some Swedish companies may prefer data hosting within Sweden or the Nordics (AWS eu-north-1, Stockholm). This is a commercial preference, not a legal requirement, but should be evaluated if clients raise concerns.

3. **Supplier personal data**: Kvalio processes supplier contact information (names, emails, phone numbers of supplier representatives). This constitutes personal data under GDPR. Supplier onboarding portal must include appropriate privacy notices and consent mechanisms.

4. **Data Protection Officer (DPO)**: Not required at Kvalio's current scale. A DPO is mandatory only if core activities involve large-scale systematic monitoring of individuals or processing of special category data — neither applies to Kvalio.

5. **IMY enforcement**: The Swedish data protection authority (IMY) has been active in enforcement, particularly around data transfers and cookie consent. Kvalio should ensure compliance with latest IMY guidance, especially regarding analytics and tracking tools used on kvalio.com/se.

---

## 5. Intellectual Property

### Trademark Protection

- **Kvalio trademark**: Currently registered with Benelux IP Office (BOIP). Should be registered with the EU Intellectual Property Office (EUIPO) for EU-wide protection including Sweden. Estimated cost: €1,500-€2,500. Timeline: 4-6 months.
- **Risk**: No trademark conflicts identified in preliminary EUIPO search. The name "Kvalio" has no prior registrations in relevant classes (Class 9: software, Class 42: SaaS services).

### Software IP

- All IP is owned by Kvalio B.V. (Dutch entity). Swedish operations will license the software from the parent company.
- Open-source compliance: Kvalio uses Django (BSD), React (MIT), PostgreSQL (PostgreSQL License), Elasticsearch (SSPL/Elastic License 2.0). The Elasticsearch license should be reviewed for SaaS distribution compliance.

---

## 6. Contract Law

### Swedish Contract Practices

- Business contracts in Sweden are typically governed by Swedish law, with disputes resolved through the Swedish courts or Swedish Arbitration Institute (SCC).
- Standard SaaS subscription agreements are well-understood in Sweden. Kvalio's existing terms should be reviewed by Swedish counsel for:
  - Compliance with Swedish Distance Selling Act (if applicable to certain customer types)
  - Appropriate choice-of-law clauses (Swedish law recommended for Swedish contracts)
  - Limitation of liability provisions (Swedish courts may scrutinize overly broad exclusions)
- **B2B SaaS contracts**: Generally enforceable as-is with minor adaptations. No Swedish-specific SaaS regulations beyond standard contract law.

---

## 7. Industry-Specific Regulations

Kvalio's product does not process regulated data (financial, health, defense). However:

1. **Supplier data sensitivity**: Some Swedish manufacturers in defense (Saab, BAE Systems Sweden) or critical infrastructure may have restrictions on supplier data being processed by foreign companies. Kvalio should clarify data handling policies for sensitive sectors.

2. **NIS2 Directive**: Effective October 2024. Applies to "essential" and "important" entities including certain manufacturers. If Kvalio's clients fall under NIS2, they may impose additional security requirements on SaaS vendors (supply chain security provisions). Kvalio's SOC 2 Type I certification is helpful but may not be sufficient for NIS2-covered clients.

---

## 8. Summary of Legal Setup Requirements

| Action                                  | Priority   | Estimated Cost | Timeline     |
|-----------------------------------------|------------|---------------|--------------|
| Register filial with Bolagsverket       | Critical   | €3K-€5K       | 2-4 weeks    |
| Skatteverket registration (F-skatt, moms) | Critical | €2K-€3K       | 2-3 weeks    |
| Swedish DPA template adaptation         | High       | €2K-€3K       | 1-2 weeks    |
| Swedish SaaS contract template          | High       | €4K-€6K       | 2-3 weeks    |
| EUIPO trademark registration            | Medium     | €1.5K-€2.5K   | 4-6 months   |
| Insurance setup (Swedish coverage)      | Medium     | €3K-€4K/year  | 2-4 weeks    |
| Elasticsearch license review            | Low        | €1K-€2K       | 1 week       |
| **Total estimated legal setup cost**    |            | **€17K-€26K** |              |

**Note**: The legal setup is straightforward and relatively inexpensive. Sweden's regulatory environment for SaaS companies is transparent and well-documented. There are no significant legal barriers to entry.
