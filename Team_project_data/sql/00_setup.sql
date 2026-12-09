IF SCHEMA_ID('staging') IS NULL EXEC('CREATE SCHEMA staging');

IF SCHEMA_ID('star_schema') IS NULL EXEC('CREATE SCHEMA star_schema');

IF OBJECT_ID('staging.customers', 'U') IS NULL
CREATE TABLE staging.customers (
    customer_id varchar(10),
    first_name varchar(50),
    last_name varchar(50),
    email varchar(100),
    phone varchar(20),
    city varchar(50),
    country varchar(50),
    signup_date date
);

IF OBJECT_ID('staging.customer_updates', 'U') IS NULL
CREATE TABLE staging.customer_updates (
    customer_id varchar(10),
    first_name varchar(50),
    last_name varchar(50),
    email varchar(100),
    phone varchar(20),
    city varchar(50),
    country varchar(50),
    signup_date date,
    updated_at date
);

IF OBJECT_ID('staging.products', 'U') IS NULL
CREATE TABLE staging.products (
    product_id int,
    title varchar(200),
    category varchar(50),
    brand varchar(100),
    price decimal(10,2)
);

IF OBJECT_ID('staging.Orders', 'U') IS NULL
CREATE TABLE staging.Orders (
    order_id varchar(12),
    customer_id varchar(10),
    order_date date,
    status varchar(20),
    payment_method varchar(30)
);

IF OBJECT_ID('staging.Order_items', 'U') IS NULL
CREATE TABLE staging.Order_items (
    order_id varchar(12),
    order_line int,
    product_id int,
    quantity int,
    unit_price decimal(10,2),
    discount decimal(5,2),
    total_amount decimal(12,2)
);

IF OBJECT_ID('star_schema.dim_date', 'U') IS NULL
CREATE TABLE star_schema.dim_date (
    date_key int PRIMARY KEY,
    full_date date NOT NULL UNIQUE,
    day_of_month tinyint NOT NULL,
    month_num tinyint NOT NULL,
    month_name varchar(10) NOT NULL,
    quarter_num tinyint NOT NULL,
    year_num smallint NOT NULL,
    weekday_name varchar(10) NOT NULL,
    is_weekend bit NOT NULL
);

IF OBJECT_ID('star_schema.dim_customer', 'U') IS NULL
CREATE TABLE star_schema.dim_customer (
    customer_key int IDENTITY(1,1) PRIMARY KEY,
    customer_id varchar(10) NOT NULL,
    first_name varchar(50) NOT NULL,
    last_name varchar(50) NOT NULL,
    email varchar(100) NOT NULL,
    phone varchar(20) NOT NULL,
    city varchar(50) NOT NULL,
    country varchar(50) NOT NULL,
    signup_date date NOT NULL,
    valid_from date NOT NULL,
    valid_to date NULL,
    is_current bit NOT NULL DEFAULT 1
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ux_dim_customer_current' AND object_id = OBJECT_ID('star_schema.dim_customer'))
CREATE UNIQUE INDEX ux_dim_customer_current ON star_schema.dim_customer (customer_id) WHERE is_current = 1;

IF OBJECT_ID('star_schema.dim_product', 'U') IS NULL
CREATE TABLE star_schema.dim_product (
    product_key int IDENTITY(1,1) PRIMARY KEY,
    product_id int NOT NULL UNIQUE,
    title varchar(200) NOT NULL,
    category varchar(50),
    brand varchar(100),
    price decimal(10,2) NOT NULL
);

IF OBJECT_ID('star_schema.Fact_table', 'U') IS NULL
CREATE TABLE star_schema.Fact_table (
    sales_key int IDENTITY(1,1) PRIMARY KEY,
    order_id varchar(12) NOT NULL,
    order_line int NOT NULL,
    date_key int NOT NULL REFERENCES star_schema.dim_date (date_key),
    customer_key int NOT NULL REFERENCES star_schema.dim_customer (customer_key),
    product_key int NOT NULL REFERENCES star_schema.dim_product (product_key),
    quantity int NOT NULL,
    unit_price decimal(10,2) NOT NULL,
    discount decimal(5,2) NOT NULL,
    total_amount decimal(12,2) NOT NULL,
    order_status varchar(20),
    payment_method varchar(30),
    loaded_at datetime2 NOT NULL DEFAULT SYSDATETIME(),
    CONSTRAINT uq_fact_order_line UNIQUE (order_id, order_line)
);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_fact_date' AND object_id = OBJECT_ID('star_schema.Fact_table'))
CREATE INDEX ix_fact_date ON star_schema.Fact_table (date_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_fact_customer' AND object_id = OBJECT_ID('star_schema.Fact_table'))
CREATE INDEX ix_fact_customer ON star_schema.Fact_table (customer_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_fact_product' AND object_id = OBJECT_ID('star_schema.Fact_table'))
CREATE INDEX ix_fact_product ON star_schema.Fact_table (product_key);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'ix_dim_customer_lookup' AND object_id = OBJECT_ID('star_schema.dim_customer'))
CREATE INDEX ix_dim_customer_lookup ON star_schema.dim_customer (customer_id, valid_from);

CREATE OR ALTER VIEW star_schema.vw_monthly_sales AS
SELECT d.year_num, d.month_num,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.quantity) AS units,
       SUM(f.total_amount) AS revenue
FROM star_schema.Fact_table f
JOIN star_schema.dim_date d ON d.date_key = f.date_key
WHERE f.order_status NOT IN ('cancelled', 'returned')
GROUP BY d.year_num, d.month_num;

CREATE OR ALTER VIEW star_schema.vw_top_products AS
SELECT p.product_id, p.title, p.category,
       SUM(f.quantity) AS units_sold,
       SUM(f.total_amount) AS revenue
FROM star_schema.Fact_table f
JOIN star_schema.dim_product p ON p.product_key = f.product_key
WHERE f.order_status NOT IN ('cancelled', 'returned')
GROUP BY p.product_id, p.title, p.category;

CREATE OR ALTER VIEW star_schema.vw_sales_by_country AS
SELECT c.country,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.total_amount) AS revenue
FROM star_schema.Fact_table f
JOIN star_schema.dim_customer c ON c.customer_key = f.customer_key
WHERE f.order_status NOT IN ('cancelled', 'returned')
GROUP BY c.country;
