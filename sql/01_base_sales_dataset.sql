USE AdventureWorks2025;
GO

SELECT
    -- Order
    soh.SalesOrderID,
    soh.OrderDate,

    -- Customer
    soh.CustomerID,

    -- Territory
    soh.TerritoryID,
    st.Name AS TerritoryName,
    st.[Group] AS Region,

    -- Product
    sod.ProductID,
    p.Name AS ProductName,
    psc.Name AS SubcategoryName,
    pc.Name AS CategoryName,

    -- Sales
    sod.OrderQty,
    sod.UnitPrice,
    sod.UnitPriceDiscount,
    sod.LineTotal,

    -- Cost
    p.StandardCost,

    -- Calculated metrics
    sod.OrderQty * p.StandardCost AS EstimatedCost,

    sod.LineTotal - (sod.OrderQty * p.StandardCost) AS EstimatedProfit

FROM Sales.SalesOrderDetail sod

INNER JOIN Sales.SalesOrderHeader soh
    ON sod.SalesOrderID = soh.SalesOrderID

INNER JOIN Production.Product p
    ON sod.ProductID = p.ProductID

LEFT JOIN Production.ProductSubcategory psc
    ON p.ProductSubcategoryID = psc.ProductSubcategoryID

LEFT JOIN Production.ProductCategory pc
    ON psc.ProductCategoryID = pc.ProductCategoryID

LEFT JOIN Sales.SalesTerritory st
    ON soh.TerritoryID = st.TerritoryID;