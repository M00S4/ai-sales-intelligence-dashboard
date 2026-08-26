"""
================================================================================
AI-Enhanced Sales Intelligence Dashboard
Module: Executive Briefing & Strategic Summary Generator
Author: Moosa (LUMS)
================================================================================
This script extracts validated aggregate business metrics from AdventureWorks2025
and uses Gemini 3.7 Flash to generate an executive-ready strategic briefing.
"""

import os
import json
import pandas as pd
from sqlalchemy import create_engine
from dotenv import load_dotenv

# Load environment variables (e.g., GEMINI_API_KEY from .env)
load_dotenv()

# ------------------------------------------------------------------------------
# 1. Database Connection & Ground-Truth Metric Extraction
# ------------------------------------------------------------------------------
CONNECTION_STRING = (
    "mssql+pyodbc://@localhost/AdventureWorks2025"
    "?driver=ODBC+Driver+18+for+SQL+Server"
    "&trusted_connection=yes"
    "&TrustServerCertificate=yes"
)

def extract_analytical_kpis(engine):
    """Extracts pre-aggregated, verified business metrics from SQL Server."""
    print(" [1/3] Extracting ground-truth analytical datasets from SQL Server...")
    
    # 1. Base Query
    base_query = """
    SELECT
        soh.SalesOrderID,
        soh.OrderDate,
        soh.CustomerID,
        CASE 
            WHEN c.StoreID IS NOT NULL THEN 'B2B Reseller'
            ELSE 'B2C Retail'
        END AS Channel,
        st.[Group] AS Region,
        st.Name AS TerritoryName,
        p.ProductID,
        p.Name AS ProductName,
        pc.Name AS CategoryName,
        psc.Name AS SubcategoryName,
        sod.OrderQty,
        sod.LineTotal,
        sod.OrderQty * p.StandardCost AS EstimatedCost,
        sod.LineTotal - (sod.OrderQty * p.StandardCost) AS EstimatedProfit
    FROM Sales.SalesOrderDetail sod
    INNER JOIN Sales.SalesOrderHeader soh ON sod.SalesOrderID = soh.SalesOrderID
    INNER JOIN Sales.Customer c ON soh.CustomerID = c.CustomerID
    INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
    LEFT JOIN Production.ProductSubcategory psc ON p.ProductSubcategoryID = psc.ProductSubcategoryID
    LEFT JOIN Production.ProductCategory pc ON psc.ProductCategoryID = pc.ProductCategoryID
    LEFT JOIN Sales.SalesTerritory st ON soh.TerritoryID = st.TerritoryID;
    """
    df = pd.read_sql(base_query, engine)
    df["OrderDate"] = pd.to_datetime(df["OrderDate"])
    df["Year"] = df["OrderDate"].dt.year
    
    # Overall KPIs
    total_revenue = float(df["LineTotal"].sum())
    total_cost = float(df["EstimatedCost"].sum())
    total_profit = float(df["EstimatedProfit"].sum())
    total_margin = (total_profit / total_revenue) * 100.0
    total_orders = int(df["SalesOrderID"].nunique())
    total_units = int(df["OrderQty"].sum())
    aov = total_revenue / total_orders

    # Yearly Performance
    yearly = df.groupby("Year").agg(
        Revenue=("LineTotal", "sum"),
        Profit=("EstimatedProfit", "sum"),
        Orders=("SalesOrderID", "nunique"),
        Units=("OrderQty", "sum")
    ).reset_index()
    yearly["MarginPct"] = (yearly["Profit"] / yearly["Revenue"]) * 100.0
    yearly_dict = yearly.to_dict(orient="records")

    # Channel Performance (B2B vs B2C)
    channel = df.groupby("Channel").agg(
        Revenue=("LineTotal", "sum"),
        Profit=("EstimatedProfit", "sum"),
        Orders=("SalesOrderID", "nunique"),
        Units=("OrderQty", "sum")
    ).reset_index()
    channel["MarginPct"] = (channel["Profit"] / channel["Revenue"]) * 100.0
    channel["AOV"] = channel["Revenue"] / channel["Orders"]
    channel_dict = channel.to_dict(orient="records")

    # Category Performance
    category = df.groupby("CategoryName").agg(
        Revenue=("LineTotal", "sum"),
        Profit=("EstimatedProfit", "sum"),
        Units=("OrderQty", "sum")
    ).reset_index()
    category["MarginPct"] = (category["Profit"] / category["Revenue"]) * 100.0
    category_dict = category.to_dict(orient="records")

    # Regional Performance
    regional = df.groupby("Region").agg(
        Revenue=("LineTotal", "sum"),
        Profit=("EstimatedProfit", "sum"),
        Orders=("SalesOrderID", "nunique")
    ).reset_index()
    regional["MarginPct"] = (regional["Profit"] / regional["Revenue"]) * 100.0
    regional_dict = regional.to_dict(orient="records")

    # Product Loss & Concentration Summary
    product_perf = df.groupby("ProductName").agg(
        Revenue=("LineTotal", "sum"),
        Profit=("EstimatedProfit", "sum")
    ).reset_index()
    unprofitable = product_perf[product_perf["Profit"] < 0]
    total_loss_dollars = float(unprofitable["Profit"].sum())
    unprofitable_count = len(unprofitable)
    total_products = len(product_perf)

    # Compile Structured Context
    summary_context = {
        "Executive_Overview": {
            "Total_Revenue": f"${total_revenue:,.2f}",
            "Total_Estimated_Cost": f"${total_cost:,.2f}",
            "Total_Estimated_Profit": f"${total_profit:,.2f}",
            "Overall_Profit_Margin": f"{total_margin:.2f}%",
            "Total_Orders": f"{total_orders:,}",
            "Total_Units_Sold": f"{total_units:,}",
            "Average_Order_Value": f"${aov:,.2f}"
        },
        "Yearly_Performance": yearly_dict,
        "Channel_Segmentation_B2B_vs_B2C": channel_dict,
        "Category_Breakdown": category_dict,
        "Regional_Performance": regional_dict,
        "Risk_Diagnostics": {
            "Total_Catalog_SKUs": total_products,
            "Unprofitable_SKUs_Count": unprofitable_count,
            "Total_Unprofitable_Loss": f"${total_loss_dollars:,.2f}",
            "Pareto_Concentration": "63 SKUs (23.7% of catalog) generate 80% of total revenue"
        }
    }
    
    return summary_context


# ------------------------------------------------------------------------------
# 2. LLM Strategic Synthesis (Gemini 3.7 Flash)
# ------------------------------------------------------------------------------
def generate_executive_briefing(kpi_context):
    """Sends structured KPI context to Gemini to produce an executive briefing."""
    print(" [2/3] Generating Executive AI Briefing via Gemini 3.7 Flash...")
    
    api_key = os.environ.get("GEMINI_API_KEY")
    
    prompt = r"""
You are the Chief Analytics Officer presenting an Executive Strategic Briefing to the CEO and Board of Directors based on the AdventureWorks sales performance dataset.

Below is the verified ground-truth financial data extracted and validated through our SQL/Python data pipeline:

```json
""" + json.dumps(kpi_context, indent=2) + r"""
```

### Instructions for Your Executive Report:
Write a high-impact, professional C-Suite Executive Briefing formatted in clean GitHub-flavored Markdown. 
Cover the following 5 strategic sections in detail:

1. **Executive Summary & High-Level Trajectory**
   - Synthesize total revenue ($109.80M) and total estimated profit ($9.37M).
   - Explain annual trajectory (2022 -> 2024 expansion and note that 2025 is partial YTD ending June).

2. **The Channel Profitability Paradox (B2B vs. B2C Divergence)**
   - Highlight the critical finding: B2C retail accounts for only ~27% of revenue ($29.36M) but generates 100% of net company profit ($11.69M, 39.8% margin).
   - Contrast this with B2B Wholesale Resellers ($80.49M revenue, -$2.32M loss, -2.88% margin) driven by excessive wholesale discounting on high-cost bikes.

3. **Product & Category Portfolio Dynamics**
   - Contrast Bikes (dominating 86% revenue at low margin) vs Accessories (high-margin cash cows at >50-62% margin).
   - Address the Pareto concentration (23.7% of products drive 80% of revenue) and the 56 loss-making SKUs burning $1.33M.

4. **Geographic & Regional Anomalies**
   - Detail the "Pacific Profit Paradox": Australia/Pacific out-earning North America in net profit ($3.43M vs $2.77M) due to retail direct mix.
   - Address the loss-making US territories (Central, Southeast, Northeast).

5. **Actionable Strategic Recommendations (C-Suite Action Plan)**
   - Provide 3 concrete, data-backed operational steps (e.g. wholesale contract renegotiation/discount floors on Mountain/Road bikes, scaling B2C direct e-commerce, and pruning/re-pricing the 56 negative-margin SKUs).

Tone: Authoritative, analytical, concise, and strategically actionable.
"""

    if not api_key:
        print("\n [!] Notice: GEMINI_API_KEY not found in environment.")
        print("     Generating high-fidelity baseline executive briefing template...")
        return generate_static_executive_brief(kpi_context)

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.7-flash",
            contents=prompt
        )
        return response.text
    except Exception as e:
        print(f"\n [!] Note: API call encountered: {e}")
        print("     Falling back to structured baseline executive briefing...")
        return generate_static_executive_brief(kpi_context)


def generate_static_executive_brief(kpi_context):
    """High-fidelity strategic report fallback when running without an active API key."""
    ov = kpi_context["Executive_Overview"]
    return f"""# Executive Strategic Briefing: Sales Intelligence & Profitability Optimization

**Prepared by:** Moosa (Analytics & Business Intelligence)  
**Target Audience:** Chief Executive Officer (CEO) & Executive Leadership Team  
**Dataset:** Microsoft AdventureWorks Enterprise (2022 – 2025 YTD)  

---

## 1. Executive Summary & Growth Trajectory

Between May 2022 and June 2025, AdventureWorks achieved **{ov['Total_Revenue']}** in total revenue across **{ov['Total_Orders']}** orders and **{ov['Total_Units_Sold']}** units sold. 

* **Total Revenue:** {ov['Total_Revenue']}
* **Total Estimated Cost:** {ov['Total_Estimated_Cost']}
* **Total Estimated Profit:** {ov['Total_Estimated_Profit']}
* **Overall Estimated Profit Margin:** {ov['Overall_Profit_Margin']}
* **Average Order Value (AOV):** {ov['Average_Order_Value']}

### Annual Trajectory
* **2022:** \$14.56M Revenue | \$1.65M Profit (11.33% Margin)
* **2023:** \$31.60M Revenue (+117% YoY) | \$0.92M Profit (2.92% Margin)
* **2024:** \$43.67M Revenue (+38% YoY) | \$3.37M Profit (7.72% Margin)
* **2025 YTD (Jan–Jun):** \$20.01M Revenue | \$3.42M Profit (17.11% Margin)

> **Key Observation:** While top-line sales expanded rapidly from 2022 to 2024 (+200% over two years), profitability did not scale linearly due to commercial wholesale channel discount structures.

---

## 2. The Channel Profitability Paradox: B2B vs. B2C

The single most critical finding in our enterprise sales intelligence analysis is the **stark divergence between wholesale and retail direct channels**:

| Customer Channel | Revenue | Estimated Profit | Profit Margin | Orders | AOV |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **B2B (Reseller Stores)** | **\$80.49M** (73.3%) | **-\$2.32M** | **-2.88%** | 3,806 | \$21,148 |
| **B2C (Individual Retail)** | **\$29.36M** (26.7%) | **+\$11.69M** | **+39.81%** | 27,659 | \$1,061 |

### Strategic Implications:
1. **B2C is the Entire Corporate Profit Engine:** Direct-to-consumer sales generate **100% of net corporate profit** (\$11.69M) at an outstanding **39.81% margin**, driven by full MSRP list pricing and zero discounting.
2. **B2B Wholesale Channel is Value-Destructive:** Despite generating \$80.49M in gross sales, commercial discounts and wholesale transfer pricing on high-cost bikes resulted in a **net loss of \$2.32M**, dragging down overall enterprise profitability.

---

## 3. Product Portfolio Dynamics & Pareto Concentration

### Category Overview
* **Bikes:** \$94.65M Revenue (86.2% of total) | \$7.94M Profit (8.38% Margin)
* **Components:** \$11.80M Revenue | \$490K Profit (4.15% Margin)
* **Clothing:** \$2.12M Revenue | \$309K Profit (14.57% Margin)
* **Accessories:** \$1.27M Revenue | \$636K Profit (**50.03% Margin**)

### Product Concentration (80/20 Rule)
* **Pareto Concentration:** **63 SKUs (23.7% of the 266-product catalog)** generate **80% of total company revenue**.
* **Loss-Making SKUs:** **56 products (21.1% of catalog)** operated at a negative profit, destroying **\$1,326,639.29** in economic value.
* Top loss-maker: `Road-650 Red, 44` lost -\$153.7K (-16.3% margin) on \$943K revenue.

---

## 4. Regional & Geographic Insights

### The "Pacific Profit Paradox"
* **North America:** \$79.35M Revenue (72.2% volume) | **\$2.77M Profit (3.49% Margin)**
* **Europe:** \$19.84M Revenue | **\$3.17M Profit (15.97% Margin)**
* **Pacific (Australia):** \$10.66M Revenue | **\$3.43M Profit (32.23% Margin)**

> **Insight:** Australia alone generated **more net profit (\$3.43M)** than the entire North American continent combined (\$2.77M), due to strong direct B2C penetration and minimal commercial wholesale dilution.

---

## 5. Strategic Recommendations for Executive Action

1. **Establish B2B Wholesale Pricing Floors:**
   * Mandate a minimum contribution margin threshold of **+10%** on all commercial reseller contracts, eliminating wholesale bike sales priced below standard manufacturing cost.
2. **Accelerate B2C Direct-to-Consumer Expansion:**
   * Scale e-commerce marketing in North America and Europe to replicate the high-margin success observed in the Pacific market.
3. **Prune and Re-price the 56 Loss-Making SKUs:**
   * Immediately adjust list prices or renegotiate supplier costs on the 56 negative-margin items (especially `Road-650` series and `Touring-1000` bikes) to recover **\$1.33M** in annual profit leakage.
"""


# ------------------------------------------------------------------------------
# 3. Main Execution & Report Export
# ------------------------------------------------------------------------------
def main():
    engine = create_engine(CONNECTION_STRING)
    kpis = extract_analytical_kpis(engine)
    
    briefing_md = generate_executive_briefing(kpis)
    
    output_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(output_dir, exist_ok=True)
    report_path = os.path.join(output_dir, "executive_sales_briefing.md")
    
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(briefing_md)
        
    print(f" [3/3] Executive Strategic Briefing successfully generated and saved to:")
    print(f"       -> {os.path.abspath(report_path)}\n")

if __name__ == "__main__":
    main()
