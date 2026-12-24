CREATE TABLE orders_raw (
  "Order ID" bigint,
  "Order Item ID" bigint,
  "Customer ID" bigint,
  "Product ID" bigint,
  "Category ID" bigint,
  "Department ID" bigint,
  "Customer Segment" text,
  "Product" text,
  "Category" text,
  "Department" text,
  "Market" text,
  "Region" text,
  "Country" text,
  "Order State" text,
  "Order City" text,
  "Shipping Mode" text,
  "Payment Type" text,
  "Order Status" text,
  "Delivery Status" text,
  "Customer Country" text,
  "Customer City" text,
  "Customer State" text,
  "Shipping Days Scheduled" integer,
  "Shipping Days Actual" integer,
  "Late Delivery Risk" integer,
  "Quantity" integer,
  "Unit Price" numeric(14,2),
  "Gross Sales" numeric(14,2),
  "Discount Amount" numeric(14,2),
  "Net Sales" numeric(14,2),
  "Benefit" numeric(14,2),
  "Discount Rate" double precision,
  "Benefit Ratio" double precision,
  "Store Latitude" double precision,
  "Store Longitude" double precision,
  "Order DateTime" timestamp, "Ship DateTime" timestamp, "Order Date" date, "Ship Date" date, "Shipping Delay Days" integer, "Full Structure Period" text, "Customer State Invalid" boolean
);
CREATE INDEX ON orders_raw ("Order Item ID");
CREATE TABLE risk_raw ("Order ID" bigint, "Predicted Probability" double precision, "Predicted Late Risk" integer, "Risk Band" text);
CREATE TABLE shipping_raw ("Shipping Mode" text, "Mode Scheduled Days" integer);

-- Views remove duplicates, so re-running a producer never double counts.
CREATE VIEW clean_orders AS SELECT DISTINCT ON ("Order Item ID") * FROM orders_raw ORDER BY "Order Item ID";
CREATE VIEW order_risk AS SELECT DISTINCT ON ("Order ID") * FROM risk_raw ORDER BY "Order ID";
CREATE VIEW shipping_modes AS SELECT DISTINCT ON ("Shipping Mode") * FROM shipping_raw ORDER BY "Shipping Mode";
-- One flat table for Tableau
CREATE VIEW logistics_flat AS
SELECT o.*, r."Predicted Probability", r."Predicted Late Risk", r."Risk Band", s."Mode Scheduled Days"
FROM clean_orders o LEFT JOIN order_risk r USING ("Order ID") LEFT JOIN shipping_modes s USING ("Shipping Mode");
