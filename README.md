# AI-Enhanced Sales Intelligence Dashboard

An end-to-end data analytics project built using Microsoft's AdventureWorks2025 sales dataset.

The project takes sales data from SQL Server, performs data cleaning and analysis using Python and Pandas, uses SQL for business analysis and aggregations, and presents the results through an interactive Power BI dashboard. I also added a Gemini API component that uses the analyzed KPIs and trends to generate an executive-level summary and answer questions about the data.

## Tools Used

* **Python**: Pandas, NumPy
* **SQL Server**: Data extraction, joins, business queries and aggregations
* **Power BI**: Data visualization and interactive dashboard
* **Google Gemini API**: AI-generated business insights and executive summaries
* **Jupyter Notebook**: Data exploration and analysis
* **Git/GitHub**: Version control

## Project Workflow

```text
AdventureWorks2025
        |
        v
    SQL Server
        |
        |  Data extraction and business queries
        v
      Python
        |
        |  Data cleaning and analysis
        |  KPI calculations
        |  Trend and profitability analysis
        v
     Power BI
        |
        |  Interactive dashboard
        v
  Business Insights
        |
        v
   Gemini API
        |
        |  Uses validated KPIs and trends
        v
Executive Summary / Q&A
```

The main idea is to keep the calculations and numerical analysis deterministic. SQL Server and Python are responsible for calculating the actual metrics, while Gemini is used to explain the results and turn the analyzed data into a business-focused summary.

## Dataset

The project uses Microsoft's **AdventureWorks2025** database.

The main sales data contains **121,317 sales order detail records**. The analysis combines information from different tables in the AdventureWorks database to look at revenue, profit, products, categories, customers, sales channels and time-based trends.

## Analysis Performed

### Sales Performance

* Total revenue and profit
* Monthly revenue trends
* Order volume and units sold
* Average Order Value (AOV)
* Revenue growth
* Sales by product and category

### Profitability Analysis

* Estimated profit
* Profit margin
* Profitability by product
* Loss-making products
* Profitability by sales channel
* Impact of discounts on profitability

### Product Analysis

* Best performing products
* Product and category rankings
* Pareto analysis
* Products contributing most to revenue
* Products generating negative profit

### Channel Analysis

The project compares the two main sales channels:

* B2B Reseller
* B2C Online

This helps identify differences in revenue, order size and profitability between the channels.

### Time Series Analysis

Monthly sales were analyzed to identify unusual changes in revenue and investigate the reasons behind them.

For example, the analysis identified a major revenue drop in **June 2025**. Further category-level analysis showed that the drop was mainly caused by the absence of Bike sales during that month, while other categories continued to generate sales.

## Key Findings

### 1. B2B vs B2C Profitability

B2B Resellers generate significantly more revenue than B2C Online sales, but the higher revenue does not translate into higher profitability.

The analysis found that reseller sales had a negative overall profit due to factors including discounts and product costs, while the online channel maintained a much higher profit margin.

This shows why looking only at revenue can give an incomplete picture of business performance.

### 2. Category Profitability

Bikes generate the majority of the company's revenue and sales volume, but their profit margin is relatively low compared to other categories.

Accessories generate much less revenue but have a significantly higher profit margin.

This highlights the difference between products that drive revenue and products that drive profitability.

### 3. June 2025 Revenue Drop

Monthly revenue dropped significantly between May and June 2025.

A category-level investigation showed that Bike sales dropped to zero during June, while Accessories and Clothing continued to have normal sales activity.

This demonstrates how the dashboard can be used to move from identifying an anomaly to investigating its underlying cause.

## AI Component

The project includes a Gemini API component located in:

```text
src/report_generator.py
```

The AI component does not directly perform the main calculations from raw sales records.

Instead, the workflow is:

```text
SQL Server / Python
        |
        v
Validated KPIs and analysis
        |
        v
Structured context
        |
        v
Gemini API
        |
        v
Business summary / Q&A
```

This allows the AI to work with already calculated metrics instead of relying on the LLM to perform large numerical calculations itself.

The system can:

1. Query the sales database
2. Calculate and collect relevant KPIs
3. Pass the results to Gemini
4. Generate an executive-level sales briefing
5. Answer questions about the analyzed data

## Repository Structure

```text
ai-sales-intelligence-dashboard/
│
├── data/
│   └── Raw and exported analysis data
│
├── notebooks/
│   └── 01_data_exploration.ipynb
│       Data cleaning, exploration and analysis
│
├── powerbi/
│   └── sales_intelligence_dashboard.pbix
│       Power BI dashboard
│
├── reports/
│   └── executive_sales_briefing.md
│       Generated executive summary
│
├── sql/
│   ├── 01_base_sales_dataset.sql
│   │   Core sales dataset query
│   │
│   └── 02_business_queries.sql
│       Business analysis queries and aggregations
│
├── src/
│   └── report_generator.py
│       Gemini API integration and CLI assistant
│
├── .gitignore
├── README.md
└── requirements.txt
```

## Setup

### 1. Prerequisites

You will need:

* Windows
* SQL Server 2025
* SQL Server Management Studio
* AdventureWorks2025 database
* Python 3.11 or newer
* Power BI Desktop
* A Google Gemini API key if you want to use the AI component

### 2. Clone the Repository

```bash
git clone https://github.com/M00S4/ai-sales-intelligence-dashboard.git
cd ai-sales-intelligence-dashboard
```

### 3. Create the Virtual Environment

```bash
python -m venv .venv
```

Activate it in PowerShell:

```powershell
.venv\Scripts\activate
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### 4. Set the Gemini API Key

Get an API key from Google AI Studio.

For PowerShell:

```powershell
$env:GEMINI_API_KEY="your_api_key_here"
```

For Command Prompt:

```cmd
set GEMINI_API_KEY=your_api_key_here
```

### 5. Run the AI Component

From the project root:

```bash
python src/report_generator.py
```

The program provides options to:

* Generate a new executive sales briefing
* Start an interactive Q&A session using the analyzed sales data

## Power BI Dashboard

The Power BI dashboard is designed to provide an overview of sales performance and allow the user to drill down into different parts of the business.

The dashboard covers areas such as:

* Revenue
* Profit
* Profit Margin
* Orders
* Units Sold
* Average Order Value
* Monthly trends
* Product performance
* Category performance
* Sales channel performance

### 📈 Interactive Power BI Dashboard Preview

![Power BI Sales Intelligence Dashboard](reports/PowerBI-dashboard.png)

## What I Learned

Through this project I worked with an end-to-end analytics workflow rather than just analyzing a dataset in a notebook.

Some of the main things I worked with include:

* Writing SQL queries involving multiple tables
* Cleaning and analyzing data with Pandas
* Creating business KPIs
* Performing profitability analysis
* Using window functions for ranking and growth analysis
* Building an interactive Power BI dashboard
* Investigating anomalies in time-series data
* Connecting an LLM API to an existing analytics workflow
* Structuring a data analytics project using Git and GitHub

## Author

**Moosa Jafry**

BS Computer Science Student
Lahore University of Management Sciences

GitHub: https://github.com/M00S4

Repository: https://github.com/M00S4/ai-sales-intelligence-dashboard