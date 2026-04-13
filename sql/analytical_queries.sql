-- Query 1: Month-over-Month Revenue with Growth Rate
-- Business purpose: Track whether revenue is growing or declining each month
-- Window functions allow us to compare each month to the previous one

WITH MonthlyRevenue AS (
    SELECT 
        d.year_num,
        d.month_num,
        d.month_name,
        CAST(d.year_num AS VARCHAR) + '-' + RIGHT('0' + CAST(d.month_num AS VARCHAR), 2) AS month_label,
        SUM(f.revenue) AS total_revenue,
        COUNT(DISTINCT f.invoice_no) AS total_orders,
        COUNT(DISTINCT f.customer_id) AS unique_customers
    FROM fact_sales f
    JOIN dim_date d ON f.date_id = d.date_id
    GROUP BY d.year_num, d.month_num, d.month_name
)
SELECT 
    month_label,
    total_revenue,
    total_orders,
    unique_customers,
    LAG(total_revenue, 1) OVER (ORDER BY year_num, month_num) AS prev_month_revenue,
    ROUND(
        (total_revenue - LAG(total_revenue, 1) OVER (ORDER BY year_num, month_num)) 
        / NULLIF(LAG(total_revenue, 1) OVER (ORDER BY year_num, month_num), 0) * 100,
        2
    ) AS revenue_growth_pct
FROM MonthlyRevenue
ORDER BY year_num, month_num;




-- Query 2: Top Products with Running Total (Pareto / 80-20 Analysis)
-- Business purpose: Identify which products generate 80% of revenue
-- The Pareto principle says 80% of effects come from 20% of causes

WITH ProductRevenue AS (
    SELECT 
        p.stock_code,
        p.description,
        SUM(f.revenue) AS total_revenue,
        SUM(f.quantity) AS total_units,
        COUNT(DISTINCT f.customer_id) AS unique_buyers
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.stock_code, p.description
),
TotalRevenue AS (
    SELECT SUM(total_revenue) AS grand_total FROM ProductRevenue
)
SELECT 
    pr.stock_code,
    pr.description,
    pr.total_revenue,
    pr.total_units,
    pr.unique_buyers,
    ROUND(pr.total_revenue / tr.grand_total * 100, 2) AS revenue_share_pct,
    ROUND(
        SUM(pr.total_revenue) OVER (ORDER BY pr.total_revenue DESC 
                                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        / tr.grand_total * 100, 2
    ) AS cumulative_pct,
    RANK() OVER (ORDER BY pr.total_revenue DESC) AS revenue_rank
FROM ProductRevenue pr
CROSS JOIN TotalRevenue tr
ORDER BY pr.total_revenue DESC;



-- Query 3: Customer Segmentation (RFM Analysis)
-- Business purpose: Segment customers by how Recently they bought,
-- how Frequently they buy, and how Much they spend (Monetary value)
-- RFM is the foundation of customer lifecycle management

WITH CustomerMetrics AS (
    SELECT
        f.customer_id,
        c.country,
        DATEDIFF(DAY, MAX(d.full_date), '2011-12-09') AS recency_days,
        COUNT(DISTINCT f.invoice_no) AS frequency,
        SUM(f.revenue) AS monetary_value,
        MIN(d.full_date) AS first_purchase_date,
        MAX(d.full_date) AS last_purchase_date
    FROM fact_sales f
    JOIN dim_date d ON f.date_id = d.date_id
    JOIN dim_customer c ON f.customer_id = c.customer_id
    GROUP BY f.customer_id, c.country
),
RFMScores AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days ASC)    AS r_score,
        NTILE(5) OVER (ORDER BY frequency DESC)       AS f_score,
        NTILE(5) OVER (ORDER BY monetary_value DESC)  AS m_score
    FROM CustomerMetrics
)
SELECT 
    customer_id,
    country,
    recency_days,
    frequency,
    ROUND(monetary_value, 2) AS monetary_value,
    r_score,
    f_score,
    m_score,
    r_score + f_score + m_score AS rfm_total,
    CASE 
        WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent Customers'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost Customers'
        ELSE 'Potential Loyalists'
    END AS customer_segment
FROM RFMScores
ORDER BY rfm_total DESC;



-- Query 4: Store/Country Performance Comparison with Rankings
-- Business purpose: Compare performance across markets

SELECT 
    c.country,
    COUNT(DISTINCT f.customer_id) AS unique_customers,
    COUNT(DISTINCT f.invoice_no) AS total_orders,
    SUM(f.revenue) AS total_revenue,
    ROUND(AVG(f.revenue), 2) AS avg_transaction_value,
    ROUND(SUM(f.revenue) / COUNT(DISTINCT f.customer_id), 2) AS revenue_per_customer,
    RANK() OVER (ORDER BY SUM(f.revenue) DESC) AS revenue_rank,
    ROUND(SUM(f.revenue) * 100.0 / SUM(SUM(f.revenue)) OVER (), 2) AS pct_of_total_revenue
FROM fact_sales f
JOIN dim_customer c ON f.customer_id = c.customer_id
GROUP BY c.country
ORDER BY total_revenue DESC;





