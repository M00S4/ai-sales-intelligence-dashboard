/*******************************************************************************
 * AI-Enhanced Sales Intelligence Dashboard
 * Script 02: Core Business & Diagnostic Queries
 * 
 * Target Database: AdventureWorks2025 (SQL Server)
 * Author: Moosa (LUMS)
 * 
 * Topics Covered:
 *   1. Executive Monthly & MoM Revenue / Margin Performance (LAG window function)
 *   2. Product Pareto 80/20 Concentration (Running total window functions)
 *   3. Top 5 Revenue Products per Category (DENSE_RANK partition)
 *   4. Channel Analysis: B2B Resellers vs B2C Consumers
 *   5. Bottom Loss-Making B2B Accounts Diagnostic
 *******************************************************************************/

USE AdventureWorks2025;
GO

--------------------------------------------------------------------------------
-- 1. EXECUTIVE MONTHLY PERFORMANCE & MOM GROWTH
-- Business Question: How do revenue, estimated profit, and profit margin 
-- evolve month-over-month, and what is our MoM revenue growth rate?
--------------------------------------------------------------------------------
WITH MonthlyAggregates AS (
    SELECT
        YEAR(soh.OrderDate) AS OrderYear,
        MONTH(soh.OrderDate) AS OrderMonth,
        FORMAT(soh.OrderDate, 'yyyy-MM') AS YearMonth,
        COUNT(DISTINCT soh.SalesOrderID) AS TotalOrders,
        SUM(sod.OrderQty) AS TotalUnitsSold,
        CAST(SUM(sod.LineTotal) AS DECIMAL(18, 2)) AS TotalRevenue,
        CAST(SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) AS DECIMAL(18, 2)) AS TotalEstimatedProfit
    FROM Sales.SalesOrderDetail sod
    INNER JOIN Sales.SalesOrderHeader soh ON sod.SalesOrderID = soh.SalesOrderID
    INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
    GROUP BY 
        YEAR(soh.OrderDate), 
        MONTH(soh.OrderDate), 
        FORMAT(soh.OrderDate, 'yyyy-MM')
)
SELECT 
    YearMonth,
    TotalOrders,
    TotalUnitsSold,
    TotalRevenue,
    TotalEstimatedProfit,
    CAST((TotalEstimatedProfit / NULLIF(TotalRevenue, 0)) * 100.0 AS DECIMAL(6, 2)) AS ProfitMarginPct,
    CAST((TotalRevenue / NULLIF(TotalOrders, 0)) AS DECIMAL(18, 2)) AS AOV,
    -- MoM Growth using LAG() window function
    CAST(
        ((TotalRevenue - LAG(TotalRevenue, 1) OVER (ORDER BY OrderYear, OrderMonth)) 
        / NULLIF(LAG(TotalRevenue, 1) OVER (ORDER BY OrderYear, OrderMonth), 0)) * 100.0 
    AS DECIMAL(6, 2)) AS MoM_Revenue_Growth_Pct
FROM MonthlyAggregates
ORDER BY OrderYear, OrderMonth;
GO


--------------------------------------------------------------------------------
-- 2. PRODUCT PARETO 80/20 REVENUE CONCENTRATION
-- Business Question: Which products constitute the top 80% of company revenue, 
-- and how concentrated is our product catalog?
--------------------------------------------------------------------------------
WITH ProductPerformance AS (
    SELECT
        p.ProductID,
        p.Name AS ProductName,
        ISNULL(pc.Name, 'Uncategorized') AS CategoryName,
        SUM(sod.OrderQty) AS UnitsSold,
        SUM(sod.LineTotal) AS Revenue,
        SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) AS EstimatedProfit
    FROM Sales.SalesOrderDetail sod
    INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
    LEFT JOIN Production.ProductSubcategory psc ON p.ProductSubcategoryID = psc.ProductSubcategoryID
    LEFT JOIN Production.ProductCategory pc ON psc.ProductCategoryID = pc.ProductCategoryID
    GROUP BY p.ProductID, p.Name, pc.Name
),
ParetoCalculations AS (
    SELECT
        ProductID,
        ProductName,
        CategoryName,
        UnitsSold,
        Revenue,
        EstimatedProfit,
        CAST((EstimatedProfit / NULLIF(Revenue, 0)) * 100.0 AS DECIMAL(6, 2)) AS ProfitMarginPct,
        -- Running cumulative revenue
        SUM(Revenue) OVER (ORDER BY Revenue DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS RunningCumulativeRevenue,
        -- Total revenue across the whole catalog
        SUM(Revenue) OVER () AS GrandTotalRevenue
    FROM ProductPerformance
)
SELECT
    ProductID,
    ProductName,
    CategoryName,
    UnitsSold,
    CAST(Revenue AS DECIMAL(18, 2)) AS Revenue,
    CAST(EstimatedProfit AS DECIMAL(18, 2)) AS EstimatedProfit,
    ProfitMarginPct,
    CAST(RunningCumulativeRevenue AS DECIMAL(18, 2)) AS CumulativeRevenue,
    CAST((RunningCumulativeRevenue / GrandTotalRevenue) * 100.0 AS DECIMAL(6, 2)) AS CumulativeRevenuePct,
    CASE 
        WHEN (RunningCumulativeRevenue / GrandTotalRevenue) <= 0.80 THEN 'Top 80% Tier (Core Driver)'
        ELSE 'Remaining 20% Long Tail'
    END AS ParetoClassification
FROM ParetoCalculations
ORDER BY Revenue DESC;
GO


--------------------------------------------------------------------------------
-- 3. TOP 5 PRODUCTS PER CATEGORY (RANKING WITH PARTITION BY)
-- Business Question: What are the top 5 highest-grossing products in each 
-- category, and how do their profit margins compare?
--------------------------------------------------------------------------------
WITH RankedCategoryProducts AS (
    SELECT
        ISNULL(pc.Name, 'Uncategorized') AS CategoryName,
        p.Name AS ProductName,
        SUM(sod.OrderQty) AS UnitsSold,
        CAST(SUM(sod.LineTotal) AS DECIMAL(18, 2)) AS Revenue,
        CAST(SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) AS DECIMAL(18, 2)) AS EstimatedProfit,
        CAST((SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) / NULLIF(SUM(sod.LineTotal), 0)) * 100.0 AS DECIMAL(6, 2)) AS ProfitMarginPct,
        DENSE_RANK() OVER (
            PARTITION BY pc.Name 
            ORDER BY SUM(sod.LineTotal) DESC
        ) AS CategoryRank
    FROM Sales.SalesOrderDetail sod
    INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
    LEFT JOIN Production.ProductSubcategory psc ON p.ProductSubcategoryID = psc.ProductSubcategoryID
    LEFT JOIN Production.ProductCategory pc ON psc.ProductCategoryID = pc.ProductCategoryID
    GROUP BY pc.Name, p.Name
)
SELECT
    CategoryName,
    CategoryRank,
    ProductName,
    UnitsSold,
    Revenue,
    EstimatedProfit,
    ProfitMarginPct
FROM RankedCategoryProducts
WHERE CategoryRank <= 5
ORDER BY CategoryName, CategoryRank;
GO


--------------------------------------------------------------------------------
-- 4. CHANNEL PERFORMANCE: B2B (RESELLERS) VS B2C (INDIVIDUALS)
-- Business Question: How does wholesale vs retail consumer behavior differ
-- across revenue, profitability, order volume, and discount levels?
--------------------------------------------------------------------------------
SELECT
    CASE 
        WHEN c.StoreID IS NOT NULL THEN 'B2B / Reseller Store'
        ELSE 'B2C / Individual Customer'
    END AS Channel,
    COUNT(DISTINCT soh.CustomerID) AS UniqueCustomers,
    COUNT(DISTINCT soh.SalesOrderID) AS TotalOrders,
    SUM(sod.OrderQty) AS TotalUnitsSold,
    CAST(SUM(sod.LineTotal) AS DECIMAL(18, 2)) AS TotalRevenue,
    CAST(SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) AS DECIMAL(18, 2)) AS TotalEstimatedProfit,
    CAST((SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) / NULLIF(SUM(sod.LineTotal), 0)) * 100.0 AS DECIMAL(6, 2)) AS ProfitMarginPct,
    CAST(SUM(sod.LineTotal) / NULLIF(COUNT(DISTINCT soh.SalesOrderID), 0) AS DECIMAL(18, 2)) AS AOV,
    CAST(AVG(sod.UnitPriceDiscount) * 100.0 AS DECIMAL(6, 2)) AS AvgDiscountPct,
    CAST(MAX(sod.UnitPriceDiscount) * 100.0 AS DECIMAL(6, 2)) AS MaxDiscountPct
FROM Sales.SalesOrderDetail sod
INNER JOIN Sales.SalesOrderHeader soh ON sod.SalesOrderID = soh.SalesOrderID
INNER JOIN Sales.Customer c ON soh.CustomerID = c.CustomerID
INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
GROUP BY 
    CASE 
        WHEN c.StoreID IS NOT NULL THEN 'B2B / Reseller Store'
        ELSE 'B2C / Individual Customer'
    END;
GO


--------------------------------------------------------------------------------
-- 5. BOTTOM 10 LOSS-MAKING B2B RESELLER ACCOUNTS
-- Business Question: Which commercial customer accounts generated the largest
-- financial losses based on standard cost, and why?
--------------------------------------------------------------------------------
SELECT TOP 10
    c.CustomerID,
    s.Name AS StoreName,
    st.Name AS TerritoryName,
    st.[Group] AS Region,
    COUNT(DISTINCT soh.SalesOrderID) AS OrderCount,
    SUM(sod.OrderQty) AS UnitsPurchased,
    CAST(SUM(sod.LineTotal) AS DECIMAL(18, 2)) AS TotalRevenue,
    CAST(SUM(sod.OrderQty * p.StandardCost) AS DECIMAL(18, 2)) AS TotalEstimatedCost,
    CAST(SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) AS DECIMAL(18, 2)) AS TotalEstimatedProfit,
    CAST((SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) / NULLIF(SUM(sod.LineTotal), 0)) * 100.0 AS DECIMAL(6, 2)) AS ProfitMarginPct
FROM Sales.SalesOrderDetail sod
INNER JOIN Sales.SalesOrderHeader soh ON sod.SalesOrderID = soh.SalesOrderID
INNER JOIN Sales.Customer c ON soh.CustomerID = c.CustomerID
INNER JOIN Sales.Store s ON c.StoreID = s.BusinessEntityID
INNER JOIN Sales.SalesTerritory st ON soh.TerritoryID = st.TerritoryID
INNER JOIN Production.Product p ON sod.ProductID = p.ProductID
GROUP BY 
    c.CustomerID,
    s.Name,
    st.Name,
    st.[Group]
HAVING SUM(sod.LineTotal - (sod.OrderQty * p.StandardCost)) < 0
ORDER BY TotalEstimatedProfit ASC;
GO
