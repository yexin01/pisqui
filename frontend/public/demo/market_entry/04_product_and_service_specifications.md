# Product & Service Specifications — SolarEdge Italia

## Integrated Rooftop Solar-Plus-Storage for C&I Buildings

---

## 1. System Architecture

Our turnkey offering comprises four integrated components delivered as a single solution:

### 1.1 Solar Photovoltaic Array

- **Module technology**: Tier 1 monocrystalline PERC/TOPCon panels (currently sourcing from LONGi, Trina Solar, and JA Solar — selected per project based on availability and pricing)
- **Module power**: 550–610 Wp per panel (bifacial where roof structure permits)
- **System size range**: 500 kWp to 2 MWp
- **Inverter platform**: String inverters (SMA Sunny Tripower X or Huawei SUN2000), selected based on project requirements and client preferences. We are hardware-agnostic — a key differentiator vs. vertically integrated competitors.
- **Mounting system**: Ballasted flat-roof mounting (K2 Systems or Schletter) or pitched-roof clamps. Custom structural analysis performed for each project by our in-house engineering team.
- **Design standard**: IEC 61215/61730 for modules, IEC 62109 for inverters, EN 50549-1 for grid connection.

### 1.2 Battery Energy Storage System (BESS)

- **Chemistry**: Lithium iron phosphate (LiFePO4) — selected for safety, longevity, and thermal stability in commercial environments
- **Storage capacity range**: 200 kWh to 2 MWh per installation
- **Preferred suppliers**: BYD Battery-Box Premium (HVM/HVS series), Samsung SDI, or CATL (project-dependent)
- **Cycle life**: ≥6,000 cycles at 80% depth of discharge (DoD), equating to ~15+ years of daily cycling
- **Round-trip efficiency**: ≥95%
- **Safety certifications**: UL 9540A fire safety, IEC 62619, UN 38.3 transport safety
- **Integration**: DC-coupled preferred where possible (higher efficiency); AC-coupled available for retrofits

### 1.3 SolarMind™ Energy Management System

Our proprietary AI-based platform is the core differentiator. SolarMind™ is a software-hardware system consisting of:

**Edge Controller** (on-premises):
- Industrial-grade Linux-based controller (Siemens IOT2050 or equivalent)
- Real-time data acquisition from inverters, battery BMS, meters, and building loads via Modbus TCP/Sunspec
- Local optimization engine running every 15 seconds
- Operates autonomously if cloud connection is lost

**Cloud Platform** (Microsoft Azure, Europe region):
- Multi-tenant SaaS architecture
- Historical data storage and analytics
- Machine learning models for:
  - Solar generation forecasting (24h/72h ahead, using weather APIs and historical patterns)
  - Load forecasting (building consumption patterns, calendar awareness, occupancy)
  - Electricity price forecasting (day-ahead and intraday market)
  - Battery degradation modeling (optimize cycle depth to maximize battery lifetime)

**Optimization Algorithms**:
- **Primary objective**: Minimize total energy cost for the building owner
- **Secondary objectives** (configurable): Maximize self-sufficiency, minimize carbon emissions, maximize grid service revenue
- **Decision variables**: Battery charge/discharge rate, grid export/import, EV charger scheduling (if applicable)
- **Constraint handling**: Grid connection limits, battery SoC bounds, contractual obligations (O&M guarantees)

**Dashboard & Reporting**:
- Real-time energy flow visualization (solar → battery → building → grid)
- Daily/weekly/monthly savings reports
- Carbon offset tracking (aligned with GHG Protocol Scope 2)
- Anomaly detection and proactive maintenance alerts
- Multi-site portfolio view for clients with multiple installations

### 1.4 Engineering, Procurement & Construction (EPC)

Our EPC delivery includes:

1. **Feasibility study** (2–3 weeks): Roof structural assessment, shading analysis (PVsyst simulation), grid connection assessment, financial modeling (IRR, payback, NPV), preliminary system design.
2. **Detailed engineering** (3–4 weeks): Full electrical design, structural engineering, fire safety assessment, grid connection application (Netzbetreiber), building permit application (if required).
3. **Procurement** (4–6 weeks): Component sourcing, logistics, customs clearance (for Italian components), insurance arrangement.
4. **Installation** (3–6 weeks depending on system size): Mechanical mounting, electrical wiring, inverter/battery installation, commissioning, grid connection.
5. **Handover & monitoring**: System commissioning, performance testing, SolarMind™ activation, O&M contract initiation.

**Total project timeline**: 12–20 weeks from contract signing to grid connection.

## 2. Performance Guarantees

We offer industry-leading performance guarantees backed by our O&M contract:

| Guarantee                        | Level           | Duration    |
|----------------------------------|-----------------|-------------|
| **System availability**          | ≥97.0%          | 15 years    |
| **Performance ratio (PR)**       | ≥85%            | 15 years    |
| **Battery capacity retention**   | ≥70% of nominal | 10 years    |
| **SolarMind™ uptime**            | ≥99.5%          | Contract duration |
| **Response time (critical)**     | ≤4 hours        | 15 years    |
| **Response time (non-critical)** | ≤48 hours       | 15 years    |

If we fail to meet availability or PR guarantees, we pay liquidated damages equal to the estimated lost energy revenue. This gives building owners confidence in the system's bankability.

## 3. Adaptations Required for German Market

Based on our preliminary assessment, the following technical adaptations are needed:

1. **Grid code compliance**: German grid connection standards (VDE-AR-N 4105 for <135 kW, VDE-AR-N 4110 for >135 kW) differ from Italian standards (CEI 0-21). Our inverter configurations need recertification or we need to use pre-certified settings from SMA/Huawei for the German market.

2. **Niederspannungsanschlussverordnung (NAV)**: Connection to the low-voltage grid in Germany requires compliance with NAV regulations. For systems >500 kW, a Mittelspannung (medium-voltage) connection may be required, involving a transformer station.

3. **Smart meter integration**: German smart meter rollout (iMSys) is mandatory for systems >7 kW. SolarMind™ needs to integrate with the Messstellenbetreiber (metering point operator) infrastructure.

4. **Language localization**: SolarMind™ dashboard, reports, and alerts must be available in German. Currently only available in Italian and English.

5. **Data residency**: German clients may require data to be stored on EU-based servers (already the case with our Azure West Europe deployment, but may need specific German region for some clients).

6. **Labor certification**: Installation work in Germany requires Handwerkerqualifikation. We need either certified local employees or partnered Meisterbetriebe.
