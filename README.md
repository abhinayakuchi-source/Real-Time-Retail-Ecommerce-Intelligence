# 📊 Real-Time Retail & E-Commerce Intelligence Platform

<p align="center">
  <strong>An End-to-End Data Analytics, Business Intelligence & Data Engineering Project</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" />
  <img src="https://img.shields.io/badge/Power%20BI-Dashboard-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" />
  <img src="https://img.shields.io/badge/Streamlit-Application-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Excel-Analytics-217346?style=for-the-badge&logo=microsoftexcel&logoColor=white" />
  <img src="https://img.shields.io/badge/SQL-Analytics-4479A1?style=for-the-badge&logo=databricks&logoColor=white" />
  <img src="https://img.shields.io/badge/Testing-pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" />
  <img src="https://img.shields.io/badge/Project-Portfolio%20Project-success?style=for-the-badge" />
</p>

<p align="center">
  <a href="https://github.com/abhinayakuchi-source/Real-Time-Retail-Ecommerce-Intelligence">
    <img src="https://img.shields.io/badge/VIEW%20PROJECT-GitHub-181717?style=for-the-badge&logo=github&logoColor=white" />
  </a>
  <a href="docs/architecture.md">
    <img src="https://img.shields.io/badge/EXPLORE-Architecture-2563EB?style=for-the-badge&logo=diagramsdotnet&logoColor=white" />
  </a>
  <a href="docs/results_summary.md">
    <img src="https://img.shields.io/badge/VIEW-Analytics%20Results-2E8B57?style=for-the-badge&logo=googlesheets&logoColor=white" />
  </a>
</p>

---

## 👩‍💻 About the Project

**Real-Time Retail & E-Commerce Intelligence Platform** is an end-to-end data analytics and business intelligence solution developed using the Olist Brazilian E-Commerce dataset.

The project transforms raw e-commerce CSV files into meaningful business insights through a structured data engineering and analytics workflow.

It integrates PostgreSQL, Python, Excel, Power BI and Streamlit to deliver a unified analytical environment for exploring sales performance, customer behavior, product trends, delivery efficiency and business KPIs.

The platform also includes a simulated live-order monitoring system, external exchange-rate integration, statistical analysis, customer segmentation, forecasting and anomaly detection.

**Developed by:** Abhinaya Kuchi  
**Project Type:** Individual Data Analytics Portfolio Project  
**Domain:** Data Analytics, Business Intelligence & Data Engineering  
**Dataset:** Olist Brazilian E-Commerce Public Dataset

## 🚀 Explore the Project

<p align="center">
  <a href="https://github.com/abhinayakuchi-source/Real-Time-Retail-Ecommerce-Intelligence">
    <img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white" />
  </a>
  <a href="docs/architecture.md">
    <img src="https://img.shields.io/badge/Architecture-Documentation-2563EB?style=for-the-badge&logo=diagramsdotnet&logoColor=white" />
  </a>
  <a href="docs/runbook.md">
    <img src="https://img.shields.io/badge/Runbook-Setup%20Guide-0A66C2?style=for-the-badge&logo=readthedocs&logoColor=white" />
  </a>
  <a href="docs/data_dictionary.md">
    <img src="https://img.shields.io/badge/Data-Dictionary-7952B3?style=for-the-badge&logo=databricks&logoColor=white" />
  </a>
</p>

<p align="center">
  <a href="docs/results_summary.md">
    <img src="https://img.shields.io/badge/Results-Summary-2E8B57?style=for-the-badge&logo=googlesheets&logoColor=white" />
  </a>
  <a href="docs/hypothesis_results.md">
    <img src="https://img.shields.io/badge/Statistical-Hypothesis%20Tests-CC5500?style=for-the-badge&logo=scipy&logoColor=white" />
  </a>
  <a href="docs/powerbi/built_report_measures.md">
    <img src="https://img.shields.io/badge/Power%20BI-DAX%20Measures-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" />
  </a>
  <a href="docs/excel_power_query.md">
    <img src="https://img.shields.io/badge/Excel-Power%20Query-217346?style=for-the-badge&logo=microsoftexcel&logoColor=white" />
  </a>
</p>
<p align="center">
  <a href="[Visit App](https://retail-ecommerce-intelligence.streamlit.app/)">
    <img src="https://img.shields.io/badge/🚀_Live_Dashboard-Open_Streamlit_App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  </a>
  <a href="https://github.com/abhinayakuchi-source/Real-Time-Retail-Ecommerce-Intelligence">
    <img src="https://img.shields.io/badge/GitHub-View_Source_Code-181717?style=for-the-badge&logo=github" />
  </a>
</p>
**Execution:** Local Windows environment  
**Database:** PostgreSQL  
**Deployment:** Local application; public deployment is not implemented.

---

## 📑 Table of Contents

1. [Project Overview](#-project-overview)
2. [Problem Statement](#-problem-statement)
3. [Project Objectives](#-project-objectives)
4. [Key Features](#-key-features)
5. [Technology Stack](#-technology-stack)
6. [System Architecture](#-system-architecture)
7. [Database Design](#-database-design)
8. [Analytical Methods](#-analytical-methods-and-algorithms)
9. [Command Reference](#-command-and-application-reference)
10. [Project Structure](#-project-structure)
11. [Installation and Setup](#-installation-and-setup)
12. [Results and Business Insights](#-results-and-business-insights)
13. [Screenshots and Visualizations](#-screenshots-and-visualizations)
14. [Testing and Validation](#-testing-and-validation)
15. [Security Considerations](#-security-considerations)
16. [Deployment](#-deployment)
17. [Future Enhancements](#-future-enhancements)
18. [Limitations and Disclaimer](#-limitations-and-disclaimer)
19. [Author](#-author)

---

## 📌 Project Overview

Retail businesses generate large volumes of transactional data across customers, orders, payments, products and deliveries.

However, analyzing these datasets independently can lead to inconsistent business metrics, duplicate records and unreliable reporting.

This project addresses these challenges by building a structured retail intelligence platform that converts raw data into validated, analytics-ready information.

### What the Platform Does

- Collects and validates raw e-commerce datasets.
- Loads data into PostgreSQL using an incremental ETL pipeline.
- Organizes data into raw, staging, core and analytics layers.
- Performs data cleaning, transformation and reconciliation.
- Calculates business KPIs using reusable SQL definitions.
- Performs exploratory data analysis and statistical hypothesis testing.
- Segments customers using RFM analysis and K-Means clustering.
- Analyzes customer retention, cohorts and lifetime value.
- Forecasts monthly revenue using statistical models.
- Detects unusual sales and order patterns.
- Integrates external currency exchange-rate data.
- Monitors simulated incoming transactions.
- Generates Excel reports and Power BI dashboards.
- Provides interactive analytics through a seven-page Streamlit application.

### Data Classification

| Data Category | Description |
|---|---|
| Real Data | Olist e-commerce and marketing funnel datasets |
| External Data | BRL exchange rates from Frankfurter API |
| Simulated Data | Synthetic orders stored separately in the `sim` schema |
| Model Output | Forecasts, anomaly flags and analytical predictions |

**Data integrity principle:** Real, external, simulated and model-generated data are kept distinguishable throughout the platform.

---

## 🎯 Problem Statement

E-commerce datasets often contain multiple related tables, duplicate identifiers, multiple payment records per order and inconsistent metric definitions.

These challenges can result in:

- Incorrect revenue calculations.
- Duplicate customer counts.
- Inconsistent KPI reporting.
- Unreliable customer segmentation.
- Difficulties in analyzing delivery performance.
- Limited visibility into sales trends and customer behavior.

The proposed platform solves these problems through a validated ETL pipeline, a PostgreSQL data warehouse and integrated business intelligence tools.

---

## 🎯 Project Objectives

- Develop a reproducible end-to-end data pipeline.
- Build a layered PostgreSQL data warehouse.
- Perform data cleaning and transformation.
- Implement incremental and idempotent data loading.
- Create a reusable business metrics layer.
- Prevent revenue and payment double counting.
- Perform exploratory data analysis.
- Conduct statistical hypothesis testing.
- Implement RFM customer segmentation.
- Apply K-Means clustering.
- Analyze customer cohorts and lifetime value.
- Evaluate delivery performance and customer reviews.
- Develop revenue forecasting models.
- Detect unusual sales patterns.
- Integrate external API data.
- Build interactive dashboards and Excel reports.
- Implement automated testing and validation.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| CSV Validation | Validates source files, headers and record counts |
| Incremental ETL | SHA-256 fingerprints and insert-only loading |
| Data Warehouse | Six PostgreSQL schemas |
| Data Transformation | Typed columns, trimming and de-duplication |
| Data Reconciliation | Validates revenue, payment totals and row counts |
| SQL Analytics | 14 analytics views, including cohort analysis |
| RFM Analysis | Customer scoring and rule-based segmentation |
| K-Means | Customer clustering with silhouette scoring |
| Cohort Analysis | Customer retention by first-purchase month |
| CLV Analysis | Observed and assumption-based projected CLV |
| Statistical Testing | Four predefined hypothesis tests |
| Revenue Forecasting | Naive baseline and ARIMA model comparison |
| Anomaly Detection | Rolling robust z-score analysis |
| FX Integration | External BRL exchange-rate collection |
| Live Monitoring | Synthetic order stream with clear labeling |
| Streamlit | Seven interactive analytics pages |
| Excel | Formula-driven KPI and reporting workbook |
| Power BI | Executive report with eight DAX measures |
| Automated Testing | More than 130 tests across project components |
| Pipeline Automation | Centralized pipeline execution and recovery |
| Project Validation | Automated completeness checker |

---

## 🛠️ Technology Stack

### Programming and Data Analytics

<p align="center">
  <img src="https://skillicons.dev/icons?i=python,postgresql,git,github,vscode" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white" />
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white" />
  <img src="https://img.shields.io/badge/SciPy-8CAAE6?style=for-the-badge&logo=scipy&logoColor=white" />
  <img src="https://img.shields.io/badge/Scikit--Learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Statsmodels-4051B5?style=for-the-badge" />
</p>

### Database and Backend

| Technology | Purpose |
|---|---|
| PostgreSQL | Relational data warehouse |
| SQL | Data transformation and analytical queries |
| SQLAlchemy 2 | Database connectivity |
| psycopg2 | PostgreSQL driver and bulk loading |
| Python | ETL and analytics automation |

### Visualization and Reporting

<p align="center">
  <img src="https://img.shields.io/badge/Power%20BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" />
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" />
  <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" />
  <img src="https://img.shields.io/badge/Excel-217346?style=for-the-badge&logo=microsoftexcel&logoColor=white" />
</p>

| Technology | Purpose |
|---|---|
| Power BI Desktop | Executive dashboard and DAX measures |
| Streamlit | Interactive analytics application |
| Plotly | Interactive charts |
| Matplotlib | Statistical visualizations |
| Seaborn | Exploratory data visualization |
| Excel | KPI reporting and analysis |
| openpyxl | Excel workbook generation |
| Power Query | Data transformation |

### Development and Testing

| Tool | Purpose |
|---|---|
| Visual Studio Code | Development environment |
| Git and GitHub | Version control |
| pytest | Automated testing |
| Streamlit AppTest | Application testing |
| python-dotenv | Environment configuration |
| requests | External API integration |

### Dataset and External API

- **Olist Brazilian E-Commerce Public Dataset:** Transactional data.
- **Olist Marketing Funnel Dataset:** Marketing leads and closed deals.
- **Frankfurter API:** External currency exchange-rate information.

---

## 🏗️ System Architecture

The platform follows a layered data engineering architecture.

Raw source files are validated, loaded into PostgreSQL, transformed into structured warehouse tables and exposed through analytics views.

The resulting information is consumed by Python analytics, Excel, Power BI and Streamlit.

### Architecture Diagram

```mermaid
flowchart TD
    A["Olist CSV Datasets"] --> B["CSV Validation"]
    B --> C["Raw Layer"]
    C --> D["Staging Layer"]
    D --> E["Core Star Schema"]
    E --> F["Analytics Layer"]

    G["Frankfurter FX API"] --> H["External FX Data"]
    H --> E

    F --> I["Python Analytics"]
    I --> J["RFM and CLV"]
    I --> K["Forecasting"]
    I --> L["Anomaly Detection"]
    I --> M["Hypothesis Testing"]

    F --> N["Streamlit Application"]
    F --> O["Excel Workbook"]
    O --> P["Power BI Report"]

    Q["Synthetic Order Simulator"] --> R["Sim Schema"]
    R --> N
```

### Pipeline Workflow

1. Validate CSV files and column headers.
2. Load source data into PostgreSQL raw tables.
3. Transform and clean data in staging tables.
4. Build the core star schema.
5. Run data reconciliation checks.
6. Generate business analytics views.
7. Execute Python analytical models.
8. Store analytical results and generate reports.
9. Connect reporting applications to the analytics layer.

### Design Principles

- **Single source of truth:** Business metrics are defined centrally.
- **Data consistency:** Reconciliation checks prevent incorrect totals.
- **No double counting:** Items and payments are aggregated before joining.
- **Customer accuracy:** Customer analysis uses `customer_unique_id`.
- **Reproducibility:** Pipeline execution is repeatable.
- **Idempotency:** Unchanged files do not create duplicate records.
- **Transparency:** Simulated and model-generated data are clearly labeled.

---

## 🗄️ Database Design

The PostgreSQL warehouse contains six schemas.

| Schema | Purpose |
|---|---|
| `raw` | Original source data |
| `staging` | Cleaned and typed datasets |
| `core` | Central star schema |
| `analytics` | Business views and analytical results |
| `ops` | Pipeline runs, watermarks and validation |
| `sim` | Synthetic order transactions |

### Core Star Schema

**Dimension Tables**

| Table | Description |
|---|---|
| `dim_date` | Calendar information |
| `dim_customers` | Unique customer information |
| `dim_products` | Product details |
| `dim_sellers` | Seller information |
| `dim_geolocation` | Geographic information |

**Fact Tables**

| Table | Description |
|---|---|
| `fact_orders` | Order-level transactions |
| `fact_order_items` | Individual order items |
| `fact_payments` | Payment transactions |
| `fact_reviews` | Customer reviews |
| `fact_marketing_funnel` | Marketing funnel records |

### Entity Relationship Diagram

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_ORDERS : purchase_date
    DIM_CUSTOMERS ||--o{ FACT_ORDERS : places
    FACT_ORDERS ||--o{ FACT_ORDER_ITEMS : contains
    FACT_ORDERS ||--o{ FACT_PAYMENTS : paid_by
    FACT_ORDERS ||--o{ FACT_REVIEWS : receives
    DIM_PRODUCTS ||--o{ FACT_ORDER_ITEMS : includes
    DIM_SELLERS ||--o{ FACT_ORDER_ITEMS : sells
```

### Data Quality and Reconciliation

The pipeline handles important source dataset challenges:

| Data Challenge | Solution |
|---|---|
| Multiple customer identifiers | Use `customer_unique_id` for customer-level analysis |
| Multiple payments per order | Aggregate payments before joining |
| Multiple items per order | Aggregate item revenue independently |
| Duplicate review identifiers | Use documented composite keys |
| Repeated geolocation records | Aggregate by ZIP prefix |
| Incorrect source column spelling | Preserve original in raw and correct in staging |
| Canceled and unavailable orders | Apply a centralized KPI eligibility rule |
| Missing delivery dates | Exclude from delivery metrics |

The core build validates row counts, revenue totals, payment totals, date keys and orphan relationships.

---

## 🧠 Analytical Methods and Algorithms

### 1. Business KPI Calculation

The platform applies centralized business rules for calculating KPIs.

Examples:

- Total orders.
- KPI-eligible orders.
- Unique customers.
- Items revenue.
- Freight revenue.
- Average order value.
- Average review score.
- On-time delivery percentage.

Canceled and unavailable orders are excluded from KPI order calculations.

### 2. RFM Customer Segmentation

RFM analysis evaluates customers using:

- **Recency:** How recently a customer purchased.
- **Frequency:** How frequently a customer purchased.
- **Monetary:** How much revenue a customer generated.

Customers receive scores and are assigned to rule-based segments.

| Segment | Description |
|---|---|
| repeat_active | Customers with multiple recent purchases |
| repeat_lapsing | Repeat customers with lower recency |
| new_high_value | Recent customers with high monetary value |
| new_customer | Recent customers |
| one_time_lapsed | One-time customers with low recency |
| one_time_mid | Other one-time customers |

K-Means clustering is also applied to standardized RFM features, with cluster selection based on silhouette score.

### 3. Hypothesis Testing

Four statistical questions are investigated.

| Hypothesis | Research Question | Statistical Method |
|---|---|---|
| H1 | Do review scores differ between on-time and late orders? | Mann-Whitney U |
| H2 | Is review score associated with delivery delay? | Spearman Correlation |
| H3 | Is the proportion of low reviews associated with delivery timeliness? | Chi-Square |
| H4 | Do review scores differ across payment types? | Kruskal-Wallis |

Effect sizes are reported alongside statistical significance.

Bonferroni correction is applied to control multiple testing.

### 4. Revenue Forecasting

The project compares:

- Naive last-value baseline.
- ARIMA (0,1,1).
- ARIMA (1,1,1).
- ARIMA (1,0,0).

Models are evaluated using a historical holdout period.

Evaluation metrics:

- MAE – Mean Absolute Error.
- RMSE – Root Mean Squared Error.
- MAPE – Mean Absolute Percentage Error.

The model with the lowest backtested MAE is selected.

### 5. Anomaly Detection

A rolling robust z-score approach identifies unusual daily sales and order patterns.

The algorithm uses:

- Previous 28 days of historical data.
- Rolling median.
- Median Absolute Deviation (MAD).
- Robust z-score threshold of 3.5.

Anomalies are treated as investigation signals rather than confirmed business causes.

### 6. Customer Lifetime Value

Two CLV measures are calculated:

- Observed customer revenue.
- Projected lifetime value based on an assumed customer lifetime.

Projected CLV is explicitly labeled as assumption-driven.

---

## 🔌 Command and Application Reference

### Pipeline Execution

The complete pipeline is managed using:

```powershell
python scripts/run_pipeline.py
```

### Pipeline Components

| Step | Script | Function |
|---|---|---|
| DDL | `run_ddl.py` | Create database structures |
| Raw | `run_incremental.py` | Load source files |
| Staging | `run_transform.py` | Clean and transform |
| Core | `run_core.py` | Build star schema |
| Analytics | `run_analytics.py` | Generate business views |
| Customers | `run_customer_analytics.py` | RFM, CLV and cohorts |
| Forecast | `run_forecast_anomaly.py` | Forecasting and anomalies |
| Hypothesis | `run_hypothesis_tests.py` | Statistical tests |
| EDA | `run_eda.py` | Exploratory analysis |
| Dictionary | `generate_data_dictionary.py` | Generate data dictionary |
| Results | `generate_results_summary.py` | Generate results summary |

### Useful Commands

| Task | Command |
|---|---|
| Display pipeline plan | `python scripts/run_pipeline.py --list` |
| Resume from core | `python scripts/run_pipeline.py --from core` |
| Full raw refresh | `python scripts/run_pipeline.py --full` |
| Include FX and Excel | `python scripts/run_pipeline.py --with-fx --with-excel` |
| Validate project files | `python scripts/check_project_files.py` |
| Fetch exchange rates | `python scripts/run_fx.py --cover-olist` |
| Generate simulated orders | `python scripts/run_simulator.py --batches 200 --interval 3` |
| Reset simulated orders | `python scripts/run_simulator.py --reset` |
| Export Excel workbook | `python scripts/export_excel.py` |
| Validate Power BI values | `python scripts/powerbi_reference_values.py` |
| Run tests | `python -m pytest -v` |

### Streamlit Application

Start the application:

```powershell
python -m streamlit run streamlit_app/Executive_Summary.py
```

The application contains seven pages:

| Page | Features |
|---|---|
| Executive Summary | KPI cards, monthly revenue and order trends |
| Sales Analytics | Revenue, AOV, product categories and payment mix |
| Customer Segmentation | RFM segments and K-Means analysis |
| Cohort Retention and CLV | Retention heatmap and lifetime value |
| Delivery Performance | Delivery delays and review analysis |
| Forecast and Anomalies | Revenue forecasting and unusual patterns |
| Live Transaction Monitor | Simulated real-time order monitoring |

---

## 📁 Project Structure

```text
Real-Time-Retail-Ecommerce-Intelligence/
│
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── .env.example
│
├── config/
│   └── settings.py
│
├── sql/
│   ├── ddl/
│   ├── transforms/
│   └── analytics/
│
├── src/
│   ├── common/
│   ├── etl/
│   ├── analytics/
│   └── live/
│
├── scripts/
│   ├── run_pipeline.py
│   ├── run_incremental.py
│   ├── run_transform.py
│   ├── run_core.py
│   ├── run_analytics.py
│   ├── run_customer_analytics.py
│   ├── run_forecast_anomaly.py
│   ├── run_hypothesis_tests.py
│   ├── run_eda.py
│   ├── export_excel.py
│   └── check_project_files.py
│
├── streamlit_app/
│   ├── Executive_Summary.py
│   ├── app_common.py
│   └── pages/
│
├── tests/
│   └── pytest test suite
│
├── docs/
│   ├── architecture.md
│   ├── runbook.md
│   ├── data_dictionary.md
│   ├── results_summary.md
│   ├── hypothesis_results.md
│   ├── excel_power_query.md
│   │
│   ├── powerbi/
│   │   ├── built_report_measures.md
│   │   ├── model_and_pages.md
│   │   └── dax_measures.md
│   │
│   ├── figures/
│   └── screenshots/
│
├── powerbi/
│   └── retail_intelligence.pbix
│
├── excel/
│   └── retail_intelligence.xlsx
│
└── data/
    └── raw/
```

*The structure represents the project organization. Raw datasets, logs, virtual environments and generated Excel workbooks are excluded from version control.*

---

## ⚙️ Installation and Setup

### Prerequisites

- Windows operating system.
- Python 3.11.
- PostgreSQL 18 (tested version).
- Git.
- Visual Studio Code.
- Power BI Desktop (optional).
- Microsoft Excel (optional).
- Kaggle account for dataset downloads.

### Step 1: Clone the Repository

```powershell
git clone https://github.com/abhinayakuchi-source/Real-Time-Retail-Ecommerce-Intelligence.git

cd Real-Time-Retail-Ecommerce-Intelligence
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip

python -m pip install -r requirements.txt
```

If PowerShell blocks environment activation:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Step 3: Create PostgreSQL Database

```powershell
psql -U postgres -c "CREATE USER retail_app WITH PASSWORD 'choose_a_strong_password';"

psql -U postgres -c "CREATE DATABASE retail_intelligence OWNER retail_app;"
```

### Step 4: Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Update the `.env` file:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=retail_intelligence
DB_USER=retail_app
DB_PASSWORD=YOUR_PRIVATE_PASSWORD

LOG_LEVEL=INFO
DB_CONNECT_TIMEOUT=10

DATA_RAW_DIR=data/raw

FX_API_BASE_URL=https://api.frankfurter.dev/v1
```

Never commit your actual `.env` file or database credentials.

### Step 5: Download the Datasets

Download the following datasets from Kaggle:

1. Brazilian E-Commerce Public Dataset by Olist.
2. Marketing Funnel by Olist.

Place all 11 CSV files directly inside:

```text
data/raw/
```

Check the dataset licenses before reuse.

### Step 6: Verify the Installation

```powershell
python scripts/check_project_files.py

python -m pytest -v
```

### Step 7: Execute the Complete Pipeline

```powershell
python scripts/run_pipeline.py
```

### Step 8: Launch the Streamlit Application

```powershell
python -m streamlit run streamlit_app/Executive_Summary.py
```

Open the application at:

```text
http://localhost:8501
```

### Step 9: Start the Simulated Live Monitor

Open another terminal and run:

```powershell
python scripts/run_simulator.py --batches 200 --interval 3
```

The live monitor displays synthetic transactions separately from real Olist data.

---

## 📈 Results and Business Insights

The following results represent one completed pipeline run in December 2026.

**Important:** These are measured results from the loaded Olist dataset, not estimated values.

### 1. Dataset Overview

| Dataset | Records |
|---|---:|
| Orders | 99,441 |
| Order Items | 112,650 |
| Payments | 103,886 |
| Reviews | 99,224 |
| Customers | 99,441 |
| Products | 32,951 |
| Sellers | 3,095 |
| Geolocation | 1,000,163 |
| Marketing Qualified Leads | 8,000 |
| Closed Deals | 842 |

### 2. Business KPI Results

| KPI | Result |
|---|---:|
| Total Orders | 99,441 |
| KPI-Eligible Orders | 98,207 |
| Unique Customers | 94,990 |
| Items Revenue | 13,494,400.74 BRL |
| Freight Revenue | 2,241,126.29 BRL |
| Average Order Value | 137.42 BRL |
| Average Review Score | 4.12 / 5 |
| On-Time Delivery | 93.23% |

**Data period:** September 4, 2016 – October 17, 2018.

### 3. Customer Analytics

| Metric | Result |
|---|---:|
| Customers Scored for RFM | 94,983 |
| Customers with Multiple Orders | 3.04% |
| Average Observed Revenue per Customer | 142.07 BRL |
| Median Observed Revenue per Customer | 89.89 BRL |
| Best K-Means Cluster Count | 2 |
| Silhouette Score | 0.7068 |
| Assumption-Based Projected CLV | 142.36 BRL |

### 4. Key Business Insights

**Customer Retention**

Only around 3.04% of scored customers made multiple purchases. This indicates a high proportion of one-time buyers and highlights customer retention as an important area for further investigation.

**Customer Segmentation**

The selected K-Means model produced two clusters, primarily distinguishing one-time customers from repeat customers. This is useful for basic segmentation but should not be interpreted as a highly detailed behavioral classification.

**Customer Lifetime Value**

Projected CLV depends on an assumed two-year customer lifetime. It should be interpreted as an assumption-based projection rather than a directly observed customer behavior.

**Delivery Performance**

The measured on-time delivery rate was 93.23%. Delivery performance can be explored alongside customer review scores to understand possible relationships between service quality and customer satisfaction.

**Revenue Performance**

The platform provides centralized revenue and order metrics that can be explored through SQL, Excel, Power BI and Streamlit.

### Generated Results

For the complete statistical results, model evaluation and anomaly details, refer to:

- `docs/results_summary.md`
- `docs/hypothesis_results.md`

Regenerate the results using:

```powershell
python scripts/generate_results_summary.py
```

---

## 📸 Screenshots and Visualizations

### Power BI Executive Dashboard

The implemented Power BI report contains eight DAX measures and an executive overview.

![Power BI Executive Overview](docs/screenshots/powerbi_executive_overview.png)

**Implemented report:** One executive page with eight measures.

A more extensive six-page Power BI design with 41 measures is documented separately but has not yet been implemented.

Documentation:

- `docs/powerbi/built_report_measures.md`
- `docs/powerbi/model_and_pages.md`
- `docs/powerbi/dax_measures.md`

### Revenue Forecasting

![Revenue Forecast](docs/figures/forecast_revenue.png)

### Daily Order Anomaly Detection

![Daily Order Anomalies](docs/figures/anomalies_daily_orders.png)

### Customer Cohort Retention

![Cohort Retention](docs/figures/cohort_retention.png)

*All figures are generated from the analytical pipeline. Forecasts and anomaly indicators represent statistical model outputs.*

---

## 🧪 Testing and Validation

The project includes automated testing using pytest, Streamlit AppTest and database reconciliation checks.

More than 130 tests cover different areas of the application.

### Testing Coverage

| Test Area | Validation |
|---|---|
| Configuration | Environment variables and secret handling |
| CSV Validation | Missing files, incorrect headers and duplicate columns |
| ETL | Incremental loading and idempotency |
| SQL | DDL and database structure |
| Data Quality | Row counts and duplicate handling |
| Reconciliation | Revenue and payment totals |
| Analytics | RFM, CLV and customer cohorts |
| Forecasting | Model selection and backtesting |
| Anomaly Detection | Robust z-score calculations |
| Statistics | Hypothesis tests and effect sizes |
| Excel | Formula generation and workbook structure |
| Streamlit | All seven application pages |
| Simulator | Synthetic transaction validation |
| Security | Sanitized database errors |
| Documentation | Project completeness validation |

### Important Validation Rules

- Missing or empty source files are rejected.
- Incorrect CSV headers are detected.
- Failed loads roll back transactions.
- Unchanged files do not introduce duplicate records.
- Revenue and payment totals are reconciled.
- Simulated order IDs do not overlap with real order IDs.
- Simulated records remain flagged as synthetic.
- Statistical functions are checked against known test cases.
- Missing historical months are handled during forecasting.
- Empty-data application scenarios are tested.

Run all tests:

```powershell
python -m pytest -v
```

Database-dependent tests may skip when the database is unreachable.

---

## 🔐 Security Considerations

The project follows basic security practices:

- Credentials are stored in environment variables.
- `.env` is excluded from Git.
- `.env.example` contains placeholders only.
- Default placeholder passwords are rejected.
- Database credentials are not exposed in logs.
- Database errors are sanitized before display.
- User-supplied query values are parameterized.
- Dynamic table names use predefined internal lists.
- A dedicated PostgreSQL database user is used.
- Raw datasets and generated workbooks are excluded from version control.
- Synthetic transactions are isolated in a separate schema.

**Note:** This is an educational portfolio project, not a production-ready commercial system.

---

## ☁️ Deployment

The platform currently runs locally on Windows using a local PostgreSQL database.

It has not been deployed to a public server.

### Potential Deployment Architecture

| Component | Possible Platform |
|---|---|
| Database | Managed PostgreSQL |
| Application | Streamlit Community Cloud |
| Application Hosting | Container hosting platform |
| Secrets | Managed secret storage |
| Pipeline Automation | Scheduled jobs or CI/CD |

A public deployment would require database access configuration, application authentication, secure secret management and network restrictions.

---

## 🔮 Future Enhancements

The following improvements are planned:

- Implement the complete six-page Power BI dashboard.
- Add a dedicated marketing funnel analytics page.
- Integrate USD-based revenue reporting.
- Add market basket analysis.
- Develop seller performance analytics.
- Implement update-aware incremental loading.
- Schedule automated ETL execution.
- Introduce continuous integration using GitHub Actions.
- Containerize the application using Docker.
- Explore dbt for transformation management.
- Implement advanced data quality monitoring.
- Deploy a secure read-only online demo.
- Explore more advanced forecasting models when additional historical data becomes available.

---

## ⚠️ Limitations and Disclaimer

This project is developed for educational purposes and to demonstrate practical data analytics and engineering skills.

Current limitations include:

- The dataset covers approximately two years of transactions.
- Yearly seasonality is not modeled.
- Repeat purchasing is relatively uncommon.
- Cohort retention estimates can fluctuate for small cohorts.
- Hypothesis tests identify associations, not causal relationships.
- Projected CLV depends on an analyst-defined lifetime assumption.
- Incremental loading is insert-only and does not update existing records.
- Staging and core tables are rebuilt during pipeline execution.
- RFM ties are resolved using row order.
- Synthetic transactions are used only to demonstrate monitoring.
- Forecasts and anomaly flags are statistical outputs, not guaranteed predictions.
- The implemented Power BI report contains one page and eight measures; the expanded design remains documentation.
- The Frankfurter API client uses a configurable v1 endpoint documented as deprecated.

The Olist datasets are publicly available research datasets. Their applicable licensing terms should be checked before reuse.

---

## 👩‍💻 Author

<p align="center">
  <strong>ABHINAYA KUCHI</strong>
  <br/>
  B.Tech – Artificial Intelligence and Data Science
  <br/>
  Prathyusha Engineering College
  <br/>
  Aspiring Data Analyst | Python | SQL | Power BI | Data Analytics
</p>

<p align="center">
  <a href="https://github.com/abhinayakuchi-source">
    <img src="https://img.shields.io/badge/GitHub-Abhinaya%20Kuchi-181717?style=for-the-badge&logo=github&logoColor=white" />
  </a>
  <a href="https://abhinayakuchi-source.github.io/kuchi-abhinaya-portfolio/">
    <img src="https://img.shields.io/badge/Portfolio-Visit%20Website-0A66C2?style=for-the-badge&logo=googlechrome&logoColor=white" />
  </a>
  <a href="https://www.linkedin.com/">
    <img src="https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white" />
  </a>
</p>

---

## ⭐ Support the Project

If you find this project interesting, consider supporting it by giving the repository a star.

<p align="center">
  <a href="https://github.com/abhinayakuchi-source/Real-Time-Retail-Ecommerce-Intelligence">
    <img src="https://img.shields.io/badge/⭐%20STAR%20THIS%20REPOSITORY-GitHub-181717?style=for-the-badge&logo=github&logoColor=white" />
  </a>
</p>

**Thank you for exploring my Real-Time Retail & E-Commerce Intelligence Platform!**

<p align="center">
  <strong>Designed and Developed by Abhinaya Kuchi</strong>
  <br/>
  <sub>Turning Retail Data into Meaningful Business Insights.</sub>
</p>
