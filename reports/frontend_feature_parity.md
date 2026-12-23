# NightOwl Intelligence — Phase 6C Functional Parity Mapping

Maps every original capability and competition requirement to its Phase 6C institutional route, component, backend endpoint, test coverage, and status.

| Requirement / Original Feature | Original Implementation | Phase 6C Route | Component | Backend Endpoint | Test Coverage | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Executive summary & KPIs | `app.py` | `/` | `OverviewPage.tsx` | `GET /api/v1/overview` | `test_api.py`, `app.test.tsx` | **ENHANCED** |
| Strategic priorities agenda | N/A | `/priorities` | `StrategicPrioritiesPage.tsx` | Live Overview/Markets/Fin/Exp | `app.test.tsx` | **NEW (6C)** |
| 16-week trend w/ launch marker | `app.py` | `/` | `OverviewPage.tsx` | `GET /api/v1/overview` | `test_api.py` | **PARITY** |
| Night contribution waterfall | `app.py` / `pages/1` | `/`, `/financials` | `OverviewPage`, `FinancialPerformancePage` | `GET /api/v1/overview`, `/financials` | `test_api.py` | **ENHANCED** |
| Day vs. night statement & decomposition | `pages/1_Unit_Economics.py` | `/financials` | `FinancialPerformancePage.tsx` | `GET /api/v1/financials` | `test_api.py` | **ENHANCED** |
| Hourly CM (0–23 IST) | `pages/1_Unit_Economics.py` | `/financials?tab=hourly` | `FinancialPerformancePage.tsx` | `GET /api/v1/financials` | `test_api.py` | **PARITY** |
| Refund sensitivity A/B/C | `pages/1_Unit_Economics.py` | `/financials` + scope bar | `FinancialPerformancePage.tsx` | `GET /api/v1/financials` | `test_api.py` | **PARITY** |
| Continuous vs. rounded break-even | `pages/1_Unit_Economics.py` | `/financials` | `FinancialPerformancePage.tsx` | `GET /api/v1/financials` | `test_api.py`, `test_unit_economics.py` | **PARITY** |
| City comparison (Hyderabad vs. Gurugram) | `pages/2_City_and_Store_Intelligence.py` | `/markets` | `MarketIntelligencePage.tsx` | `GET /api/v1/markets` | `test_api.py` | **ENHANCED** |
| Financial Viability Matrix (bubble scatter) | N/A | `/markets`, `/` preview | `MarketIntelligencePage.tsx` | `GET /api/v1/markets` | `test_api.py` | **NEW (6C)** |
| 16-store table & store evidence drawer | `pages/2_City_and_Store_Intelligence.py` | `/markets` | `MarketIntelligencePage.tsx` | `GET /api/v1/markets` | `test_api.py` | **ENHANCED** |
| Store-night profitability heatmap | `pages/2_City_and_Store_Intelligence.py` | `/markets` | `MarketIntelligencePage.tsx` | `GET /api/v1/markets` | `test_api.py` | **PARITY** |
| Repeat ordering & frequency distribution | `pages/3_Customer_and_Operations.py` | `/operations` | `CustomerOperationsPage.tsx` | `GET /api/v1/operations` | `test_api.py` | **PARITY** |
| SLA attainment (15m/10m) vs. actual duration | `pages/3_Customer_and_Operations.py` | `/operations` | `CustomerOperationsPage.tsx` | `GET /api/v1/operations` | `test_api.py` | **PARITY** |
| Refund GMV % vs. order incidence % | `pages/3_Customer_and_Operations.py` | `/operations` | `CustomerOperationsPage.tsx` | `GET /api/v1/operations` | `test_api.py` | **PARITY** |
| Fixed 42k ITT A/B test & verdict | `pages/4_Experiment_Intelligence.py` | `/experiment` | `ExperimentLabPage.tsx` | `GET /api/v1/experiment` | `test_api.py`, `test_experiment_analysis.py` | **ENHANCED** |
| Separate-unit CI forest plots, Holm, CUPED, HC3 | `pages/4_Experiment_Intelligence.py` | `/experiment` | `ExperimentLabPage.tsx` | `GET /api/v1/experiment` | `test_experiment_analysis.py` | **ENHANCED** |
| Python-backed simulator & 3-policy compare | `pages/5_Profitability_Simulator.py` | `/simulator` | `ScenarioStudioPage.tsx` | `GET /simulator/baseline`, `POST /simulator/run` | `test_api.py`, `test_simulator.py` | **ENHANCED** |
| Click-to-load 2D sensitivity surface | Static heatmap | `/simulator` | `ScenarioStudioPage.tsx` | `POST /api/v1/simulator/run` | `test_simulator.py` | **NEW (6C)** |
| 12 official Q&A verbatim + SQL + CSV | `pages/6_Official_Business_Answers.py` | `/business-answers` | `BusinessAnswersPage.tsx` | `GET /business-answers`, `/export.csv` | `test_api.py`, `test_business_questions.py`, `app.test.tsx` | **ENHANCED** |
| Metric Evidence Catalog & Drawer | N/A | `/research/metrics` + global drawer | `MetricEvidencePage.tsx`, `EvidenceDrawer.tsx` | `GET /api/v1/metrics` | `app.test.tsx` | **NEW (6C)** |
| Interactive Data Lineage & Governance | `pages/7_Data_Quality_and_Methodology.py` | `/data-methodology?tab=...` | `DataMethodologyPage.tsx` | `GET /api/v1/data-quality` | `test_api.py`, `test_data_integrity.py` | **ENHANCED** |
| Guided Executive Presentation Mode | N/A | Global modal (`Present`) | `PresentationMode.tsx` | Live APIs | `app.test.tsx` | **NEW (6C)** |
| Streamlit fallback | `app.py` + `pages/` | `:8501` | Preserved intact | DuckDB read-only | `test_dashboard.py` (`11/11`) | **PRESERVED** |
