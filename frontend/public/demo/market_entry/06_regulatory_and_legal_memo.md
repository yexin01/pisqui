# Regulatory & Legal Memorandum — German Market Entry

## Prepared by: Studio Legale Bortolotti & Partners (Milan) in cooperation with Rechtsanwaltskanzlei Schneider (Munich)
## Date: December 2025
## Classification: Confidential — Attorney-Client Privilege

---

## 1. Corporate Structure

### Recommended Entity

We recommend establishing a **GmbH** (Gesellschaft mit beschränkter Haftung) as the German subsidiary. This is the standard corporate form for foreign companies entering Germany and offers:

- Limited liability protection for the Italian parent company
- Credibility with German customers and partners (GmbH is well-understood)
- Flexibility in profit repatriation to Italy
- Minimum share capital requirement: €25,000 (of which €12,500 must be paid in at incorporation)

**Estimated incorporation timeline**: 4–6 weeks from submission to Handelsregister, provided all documents (notarized articles of association, managing director appointment, bank confirmation of capital deposit) are prepared in advance.

### Tax Structure

- **Corporate tax (Körperschaftsteuer)**: 15% + 5.5% Solidaritätszuschlag = 15.825%
- **Trade tax (Gewerbesteuer)**: Varies by municipality. Munich: ~3.5% × 490% Hebesatz = effective ~17.15%. Total combined rate: ~33%
- **VAT (Umsatzsteuer)**: 19% standard rate. Solar installation services are subject to the reverse-charge mechanism for B2B transactions.
- **Transfer pricing**: Intercompany transactions between the Italian parent and German GmbH (e.g., SolarMind™ licensing, management fees, procurement services) must comply with the arm's-length principle under §1 AStG. Documentation requirements are strict.

### Employment Law Considerations

German employment law is significantly more protective than Italian law:
- **Notice periods**: Minimum 4 weeks, increasing with tenure (up to 7 months after 20 years)
- **Termination protection (Kündigungsschutzgesetz)**: Applies after 6 months for companies with >10 employees. Dismissal requires "socially justified" grounds.
- **Works council (Betriebsrat)**: If we reach 5+ employees, staff can request formation of a works council. Must be considered in hiring timeline.
- **Paid leave**: Minimum 24 working days/year (5-day week); market standard is 28–30 days
- **Social security contributions**: Employer pays approximately 20–22% on top of gross salary

## 2. Regulatory Requirements for Solar Installation

### 2.1 Grid Connection

All solar installations must comply with the applicable grid connection codes:

| System Size | Standard | Voltage Level | Grid Operator Approval |
|-------------|----------|---------------|------------------------|
| <135 kW     | VDE-AR-N 4105 | Niederspannung (LV) | Simplified notification |
| 135 kW – 950 kW | VDE-AR-N 4110 | Mittelspannung (MV) | Full application required |
| >950 kW | VDE-AR-N 4120 | Mittelspannung/Hochspannung | Full application + grid study |

For our target range (500 kW–2 MW), most projects will fall under **VDE-AR-N 4110** or **VDE-AR-N 4120**. This means:

1. **Grid connection application** (Netzanschlussbegehren) must be submitted to the local Netzbetreiber (DSO) at least 8 weeks before planned commissioning.
2. **Grid compatibility study** (Netzverträglichkeitsprüfung) is required for systems >500 kW. The DSO has 8 weeks to respond. If the grid cannot accommodate the full export capacity, curtailment rules apply.
3. **Commissioning protocol** (Inbetriebnahmeprotokoll) must be signed by a certified Elektrofachkraft and submitted to the DSO.

### 2.2 EEG Registration and Feed-in Tariff

All solar systems must be registered in the **Marktstammdatenregister (MaStR)** — the German energy market master data register — within one month of commissioning.

For systems in our size range:
- **750 kW – 2 MW**: Must participate in auction (Ausschreibung) for feed-in tariff, OR opt for "sonstige Direktvermarktung" (market-based sale via power purchase agreement or spot market). The auction route provides a guaranteed tariff but requires competitive bidding.
- **<750 kW**: Can claim the regulated feed-in tariff (currently ~€0.068/kWh for partial feed-in) without auction.

**Recommendation**: For our initial projects, design systems at or below 750 kW to avoid the auction requirement and simplify project economics for clients.

### 2.3 Battery Storage Regulations

Battery installations are subject to:
- **BImSchG (Federal Immission Control Act)**: Not typically applicable for rooftop BESS below 10 MWh, but local building codes may require fire safety assessment.
- **DIN EN 62619**: Safety requirements for rechargeable batteries in industrial applications. Our LiFePO4 batteries are pre-certified.
- **UL 9540A**: Thermal runaway safety testing. Required by most German insurers for commercial battery installations.
- **VDE-AR-E 2510-50**: Grid integration requirements for battery storage systems. Mandates specific active/reactive power control capabilities.

### 2.4 Building Permits

- Rooftop solar systems generally **do not require a building permit** (genehmigungsfrei) in most Bundesländer, provided they do not alter the building's structural integrity or fire safety classification.
- **Exception**: Systems on listed buildings (Denkmalschutz) always require approval from the Untere Denkmalschutzbehörde.
- Battery storage rooms may require a fire safety assessment (Brandschutznachweis) if located inside the building. Outdoor containerized BESS units are generally exempt.

## 3. Product Certification

### 3.1 CE Marking

Our inverters and battery systems already carry CE marking for the Italian/EU market. However, the following German-specific compliance must be verified:

1. **Niederspannungsrichtlinie (2014/35/EU)**: Covered by existing CE marking.
2. **EMV-Richtlinie (2014/30/EU)**: Electromagnetic compatibility. May require additional testing for the German grid environment, particularly for systems >500 kW connected to Mittelspannung.
3. **Maschinenrichtlinie (2006/42/EG)**: Applicable to battery systems with automated mechanical components.

### 3.2 Grid Code Certificates

- All inverters must carry a **Einheitenzertifikat** (unit certificate) per VDE-AR-N 4110/4120, issued by an accredited certification body (e.g., TÜV Rheinland, DEKRA, VDE Testing).
- The complete system must have an **Anlagenzertifikat** (system certificate) for grid connection approval.
- **SMA and Huawei inverters** (our preferred brands) already hold German grid code certificates. No additional certification needed for the inverters themselves.
- **SolarMind™ EMS**: As the EMS controls battery charge/discharge and grid export, it may be classified as a grid-relevant component requiring VDE compliance verification. We recommend proactive engagement with TÜV Rheinland to clarify this.

## 4. Data Protection (GDPR/DSGVO)

SolarMind™ collects and processes the following personal/operational data:
- Building owner contact information
- Energy consumption data (potentially reveals business activity patterns)
- GPS location of installations
- System performance data

Under the DSGVO (German implementation of GDPR):
- A **Datenschutzbeauftragter** (Data Protection Officer) must be appointed if we regularly process personal data as a core activity (likely once we have 10+ installations).
- **Data residency**: While GDPR does not strictly require data to be stored in Germany, many German commercial clients contractually require data to remain within Germany or the EU. Our Azure West Europe deployment (Netherlands) is compliant, but we recommend adding Azure Germany West Central (Frankfurt) as an option for sensitive clients.
- **Auftragsverarbeitungsvertrag (AVV)**: We must execute data processing agreements with all subprocessors (Microsoft Azure, any third-party APIs used by SolarMind™).

## 5. Insurance Requirements

Minimum insurance coverage recommended for German operations:

| Insurance Type                  | Minimum Coverage | Estimated Premium (Annual) |
|--------------------------------|------------------|---------------------------|
| **Betriebshaftpflicht** (General liability) | €5M | €8,000–12,000 |
| **Berufshaftpflicht** (Professional indemnity) | €2M | €5,000–8,000 |
| **Produkthaftpflicht** (Product liability) | €5M | €10,000–15,000 |
| **Bauherrenhaftpflicht** (Construction liability) | €5M per project | €3,000–5,000/project |
| **D&O Insurance** | €1M | €4,000–6,000 |
| **Cyber Insurance** (for SolarMind™) | €2M | €6,000–10,000 |

## 6. Key Recommendations

1. **Incorporate GmbH immediately** — this is the critical-path dependency for all other activities.
2. **Engage Steuerberater early** — German tax compliance is complex; quarterly advance tax payments begin immediately.
3. **Design initial projects ≤750 kW** to avoid EEG auction requirements.
4. **Obtain Anlagenzertifikat pre-approval** from TÜV Rheinland for our standard system configurations before first project.
5. **Draft standard AVV template** in German for SolarMind™ clients.
6. **Secure comprehensive insurance package** before first installation begins.
