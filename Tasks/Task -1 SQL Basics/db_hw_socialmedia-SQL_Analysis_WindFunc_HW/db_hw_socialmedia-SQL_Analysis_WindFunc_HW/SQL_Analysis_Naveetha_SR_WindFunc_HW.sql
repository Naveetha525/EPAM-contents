SELECT 'countries' AS table_name, COUNT(1) FROM sh.countries UNION ALL 
SELECT 'customers', COUNT(1) FROM sh.customers UNION ALL 
SELECT 'channels', COUNT(1) FROM sh.channels UNION ALL 
SELECT 'times', COUNT(1) FROM sh.times UNION ALL 
SELECT 'products', COUNT(1) FROM sh.products UNION ALL 
SELECT 'promotions', COUNT(1) FROM sh.promotions UNION ALL 
SELECT 'costs', COUNT(1) FROM sh.costs UNION ALL 
SELECT 'sales', COUNT(1) FROM sh.sales UNION ALL 
SELECT 'supplementary_demographics', COUNT(1) FROM sh.supplementary_demographics 
UNION ALL 
SELECT 'profits', COUNT(1) FROM sh.profits; 



/*Task 1. Window Functions: Create a query to produce a sales report highlighting the top customers with the highest sales across different sales channels. This report should list the top 5 customers for each channel. Additionally, calculate a key performance indicator (KPI) called 'sales_percentage,' which represents the percentage of a customer's sales relative to the total sales within their respective channel. 
Please format the columns as follows:
Display the total sales amount with two decimal places
Display the sales percentage with five decimal places and include the percent sign (%) at the end
Display the result for each channel in descending order of sales*/

WITH customer_channel_sales AS (
    SELECT
        ch.channel_desc,
        c.cust_id,
        c.cust_first_name,
        c.cust_last_name,
        SUM(s.amount_sold) AS total_sales
    FROM sh.sales s
    INNER JOIN sh.customers c
        ON s.cust_id = c.cust_id
    INNER JOIN sh.channels ch
        ON s.channel_id = ch.channel_id
    GROUP BY
        ch.channel_desc,
        c.cust_id,
        c.cust_first_name,
        c.cust_last_name
),
ranked_customers AS (
    SELECT
        channel_desc,
        cust_id,
        cust_first_name || ' ' || cust_last_name AS customer_name,
        total_sales,
        SUM(total_sales) OVER (PARTITION BY channel_desc) AS channel_total_sales,
        ROW_NUMBER() OVER (
            PARTITION BY channel_desc
            ORDER BY total_sales DESC
        ) AS rn
    FROM customer_channel_sales
)
SELECT
    channel_desc,
    cust_id,
    customer_name,
    TO_CHAR(total_sales, 'FM9999999990.00') AS total_sales,
    TO_CHAR((total_sales / channel_total_sales) * 100, 'FM990.00000') || '%' AS sales_percentage
FROM ranked_customers
WHERE rn <= 5
ORDER BY
    channel_desc,
    total_sales DESC;


/*Task 2. Window Functions
Create a query to generate a report that identifies for each channel and throughout the entire period, the regions with the highest quantity of products sold (quantity_sold). 
The resulting report should include the following columns:
CHANNEL_DESC , COUNTRY_REGION
SALES: This column will display the number of products sold (quantity_sold) with two decimal places.
SALES %: This column will show the percentage of maximum sales in the region (as displayed in the SALES column) compared to the total sales for that channel. The sales percentage should be displayed with two decimal places and include the percent sign (%) at the end.
Display the result in descending order of SALES*/


WITH region_channel_sales AS (
    SELECT
        ch.channel_desc,
        co.country_region,
        SUM(s.quantity_sold) AS region_sales
    FROM sh.sales s
    INNER JOIN sh.channels ch
        ON s.channel_id = ch.channel_id
    INNER JOIN sh.customers c
        ON s.cust_id = c.cust_id
    INNER JOIN sh.countries co
        ON c.country_id = co.country_id
    GROUP BY
        ch.channel_desc,
        co.country_region
), ranked_regions AS (
    SELECT
        channel_desc,
        country_region,
        region_sales,
        SUM(region_sales) OVER (PARTITION BY channel_desc) AS channel_total_sales,
        ROW_NUMBER() OVER (
            PARTITION BY channel_desc
            ORDER BY region_sales DESC
        ) AS rn
    FROM region_channel_sales )
SELECT
    channel_desc,
    country_region,
    TO_CHAR(region_sales, 'FM9999999990.00') AS sales,
    TO_CHAR((region_sales / channel_total_sales) * 100, 'FM990.00') || '%' AS "SALES %"
FROM ranked_regions
WHERE rn = 1
ORDER BY region_sales DESC;




/*Task 3. Window Frames
Create a query for analyzing the annual sales data for the years 1999 to 2001, focusing on different sales channels and regions: 'Americas,' 'Asia,' and 'Europe.' 
The resulting report should contain the following columns:
AMOUNT_SOLD: This column should show the total sales amount for each sales channel
% BY CHANNELS: In this column, we should display the percentage of total sales for each channel (e.g. 100% - total sales for Americas in 1999, 63.64% - percentage of sales for the channel “Direct Sales”)
% PREVIOUS PERIOD: This column should display the same percentage values as in the '% BY CHANNELS' column but for the previous year
% DIFF: This column should show the difference between the '% BY CHANNELS' and '% PREVIOUS PERIOD' columns, indicating the change in sales percentage from the previous year.
The final result should be sorted in ascending order based on three criteria: first by 'country_region,' then by 'calendar_year,' and finally by 'channel_desc'*/

WITH base_sales AS (
    SELECT
        co.country_region, t.calendar_year,ch.channel_desc,
        SUM(s.amount_sold) AS amount_sold,
        SUM(SUM(s.amount_sold)) OVER (
            PARTITION BY co.country_region, t.calendar_year
        ) AS region_year_total
    FROM sh.sales s
    INNER JOIN sh.times t      ON s.time_id = t.time_id
    INNER JOIN sh.channels ch  ON s.channel_id = ch.channel_id
    INNER JOIN sh.customers c  ON s.cust_id = c.cust_id
    INNER JOIN sh.countries co ON c.country_id = co.country_id
    WHERE co.country_region IN ('Americas', 'Asia', 'Europe')
    GROUP BY co.country_region, t.calendar_year, ch.channel_desc
),
percent_calc AS (
    SELECT country_region, calendar_year, channel_desc, amount_sold,
        (amount_sold / region_year_total) * 100 AS pct_by_channel,
        LAG((amount_sold / region_year_total) * 100)
            OVER (
                PARTITION BY country_region, channel_desc
                ORDER BY calendar_year
            ) AS pct_prev_period
    FROM base_sales
)
SELECT
    country_region,calendar_year,channel_desc,
    TO_CHAR(amount_sold, 'FM9,999,999,999') AS amount_sold,
    TO_CHAR(pct_by_channel, 'FM990.00') || ' %' AS "% BY CHANNELS",
    TO_CHAR(COALESCE(pct_prev_period, 0), 'FM990.00') || ' %' AS "% PREVIOUS PERIOD",
    TO_CHAR(pct_by_channel - COALESCE(pct_prev_period, 0),'FM990.00') || ' %' AS "% DIFF"
FROM percent_calc
WHERE calendar_year BETWEEN 1999 AND 2001
ORDER BY country_region, calendar_year,channel_desc;




