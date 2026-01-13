-- Hardware Store Management System Schema
-- Database: hardware_store_db

-- Drop everything to start fresh if needed (Safe for new setup, destructive for existing)
-- DROP DATABASE IF EXISTS hardware_store_db;
-- CREATE DATABASE hardware_store_db;

-- Connect to hardware_store_db before running this script if running manually
-- \c hardware_store_db

-- ==============================================
-- 1. SCHEMAS
-- ==============================================
CREATE SCHEMA IF NOT EXISTS auth_schema;
CREATE SCHEMA IF NOT EXISTS inventory;
CREATE SCHEMA IF NOT EXISTS sales;
CREATE SCHEMA IF NOT EXISTS purchases;
CREATE SCHEMA IF NOT EXISTS accounts;
CREATE SCHEMA IF NOT EXISTS tax;
CREATE SCHEMA IF NOT EXISTS reports;

-- ==============================================
-- 2. AUTH SCHEMA (Users & Roles)
-- ==============================================

CREATE TABLE auth_schema.roles (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL, -- Super Admin, Storekeeper, Cashier, Accountant, Manager
    permissions JSONB DEFAULT '{}', -- List of allowed actions
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE auth_schema.users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    role_id INTEGER REFERENCES auth_schema.roles(id),
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE auth_schema.audit_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES auth_schema.users(id),
    action VARCHAR(50) NOT NULL,
    table_name VARCHAR(50),
    record_id INTEGER,
    details JSONB,
    ip_address VARCHAR(45),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- 3. INVENTORY SCHEMA (Hardware Focused)
-- ==============================================

CREATE TABLE inventory.categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    parent_id INTEGER REFERENCES inventory.categories(id),
    slug VARCHAR(100) UNIQUE
);

CREATE TABLE inventory.brands (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE inventory.products (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(50) UNIQUE NOT NULL, -- Stock Keeping Unit
    barcode VARCHAR(100) UNIQUE, -- Barcode / QR Code content
    category_id INTEGER REFERENCES inventory.categories(id),
    brand_id INTEGER REFERENCES inventory.brands(id),
    
    item_type VARCHAR(20) NOT NULL CHECK (item_type IN ('LOOSE', 'BOXED', 'HEAVY')), 
    unit VARCHAR(20) NOT NULL, -- pcs, kg, bundle, box, meter
    
    cost_price DECIMAL(12, 2) NOT NULL DEFAULT 0,
    selling_price DECIMAL(12, 2) NOT NULL DEFAULT 0,
    
    tax_rate DECIMAL(5, 2) DEFAULT 13.0, -- VAT %
    
    current_stock DECIMAL(12, 3) DEFAULT 0, -- Supports decimals for kg/meter
    min_stock_level DECIMAL(12, 3) DEFAULT 5,
    reorder_level DECIMAL(12, 3) DEFAULT 10,
    
    location_rack VARCHAR(50), -- Physical location in store
    
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_barcode ON inventory.products(barcode);
CREATE INDEX idx_products_sku ON inventory.products(sku);
CREATE INDEX idx_products_search ON inventory.products(name);

CREATE TABLE inventory.stock_adjustments (
    id BIGSERIAL PRIMARY KEY,
    product_id BIGINT REFERENCES inventory.products(id),
    adjustment_type VARCHAR(20) CHECK (adjustment_type IN ('INCREASE', 'DECREASE')),
    quantity DECIMAL(12, 3) NOT NULL,
    reason VARCHAR(50) NOT NULL, -- DAMAGE, THEFT, AUDIT, FOUND
    user_id INTEGER REFERENCES auth_schema.users(id),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ==============================================
-- 4. PURCHASES SCHEMA (Vendors & POs)
-- ==============================================

CREATE TABLE purchases.vendors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    pan_vat_number VARCHAR(20),
    contact_person VARCHAR(100),
    phone VARCHAR(20),
    email VARCHAR(100),
    address TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchases.purchase_orders (
    id BIGSERIAL PRIMARY KEY,
    po_number VARCHAR(50) UNIQUE NOT NULL,
    vendor_id INTEGER REFERENCES purchases.vendors(id),
    order_date DATE DEFAULT CURRENT_DATE,
    expected_delivery_date DATE,
    status VARCHAR(20) DEFAULT 'PENDING', -- PENDING, RECEIVED, CANCELLED, PARTIAL
    total_amount DECIMAL(14, 2) DEFAULT 0,
    created_by INTEGER REFERENCES auth_schema.users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchases.purchase_items (
    id BIGSERIAL PRIMARY KEY,
    po_id BIGINT REFERENCES purchases.purchase_orders(id),
    product_id BIGINT REFERENCES inventory.products(id),
    quantity_ordered DECIMAL(12, 3) NOT NULL,
    quantity_received DECIMAL(12, 3) DEFAULT 0,
    unit_cost DECIMAL(12, 2) NOT NULL,
    total_cost DECIMAL(14, 2) GENERATED ALWAYS AS (quantity_ordered * unit_cost) STORED
);

-- Goods Received Note (GRN) / Purchase Bill
CREATE TABLE purchases.grn (
    id BIGSERIAL PRIMARY KEY,
    po_id BIGINT REFERENCES purchases.purchase_orders(id),
    vendor_invoice_number VARCHAR(50),
    received_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    received_by INTEGER REFERENCES auth_schema.users(id),
    total_amount DECIMAL(14, 2),
    tax_amount DECIMAL(14, 2),
    grand_total DECIMAL(14, 2)
);

-- ==============================================
-- 5. SALES SCHEMA (POS & Billing)
-- ==============================================

CREATE TABLE sales.customers (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    pan_vat_number VARCHAR(20), -- Mandatory for B2B
    phone VARCHAR(20),
    address TEXT,
    is_credit_allowed BOOLEAN DEFAULT FALSE,
    credit_limit DECIMAL(14, 2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales.invoices (
    id BIGSERIAL PRIMARY KEY,
    invoice_number VARCHAR(50) UNIQUE NOT NULL, -- Auto-generated
    customer_id BIGINT REFERENCES sales.customers(id),
    
    sub_total DECIMAL(14, 2) NOT NULL,
    discount_amount DECIMAL(14, 2) DEFAULT 0,
    taxable_amount DECIMAL(14, 2) NOT NULL,
    tax_amount DECIMAL(14, 2) NOT NULL, -- 13% VAT
    grand_total DECIMAL(14, 2) NOT NULL,
    
    payment_method VARCHAR(20) DEFAULT 'CASH', -- CASH, CARD, CREDIT, QR
    status VARCHAR(20) DEFAULT 'PAID', -- PAID, PENDING (Credit), CANCELLED
    
    is_printed BOOLEAN DEFAULT FALSE,
    is_locked BOOLEAN DEFAULT FALSE, -- Cannot edit after printing
    
    created_by INTEGER REFERENCES auth_schema.users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fiscal_year VARCHAR(20) -- e.g. 2080/81
);

CREATE INDEX idx_invoices_number ON sales.invoices(invoice_number);
CREATE INDEX idx_invoices_date ON sales.invoices(created_at);

CREATE TABLE sales.invoice_items (
    id BIGSERIAL PRIMARY KEY,
    invoice_id BIGINT REFERENCES sales.invoices(id),
    product_id BIGINT REFERENCES inventory.products(id),
    product_name VARCHAR(255), -- Denormalized for history
    quantity DECIMAL(12, 3) NOT NULL,
    unit_price DECIMAL(12, 2) NOT NULL,
    discount DECIMAL(12, 2) DEFAULT 0,
    tax_amount DECIMAL(12, 2) DEFAULT 0,
    total DECIMAL(14, 2) NOT NULL
);

-- ==============================================
-- 6. ACCOUNTS SCHEMA (Double Entry)
-- ==============================================

CREATE TABLE accounts.fiscal_years (
    id SERIAL PRIMARY KEY,
    name VARCHAR(20) UNIQUE NOT NULL, -- 2080/81
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT FALSE
);

CREATE TABLE accounts.chart_of_accounts (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) CHECK (type IN ('ASSET', 'LIABILITY', 'EQUITY', 'INCOME', 'EXPENSE')),
    parent_id INTEGER REFERENCES accounts.chart_of_accounts(id)
);

CREATE TABLE accounts.journal_entries (
    id BIGSERIAL PRIMARY KEY,
    transaction_date DATE DEFAULT CURRENT_DATE,
    description TEXT,
    reference_type VARCHAR(50), -- SALES, PURCHASE, PAYMENT
    reference_id BIGINT,
    created_by INTEGER REFERENCES auth_schema.users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE accounts.journal_lines (
    id BIGSERIAL PRIMARY KEY,
    journal_id BIGINT REFERENCES accounts.journal_entries(id),
    account_id INTEGER REFERENCES accounts.chart_of_accounts(id),
    debit DECIMAL(14, 2) DEFAULT 0,
    credit DECIMAL(14, 2) DEFAULT 0
);

-- Check constraint: Total Debit must equal Total Credit per Journal is usually enforced by App logic or Trigger
-- We'll assume App Logic for now to keep SQL simple but robust.

-- ==============================================
-- 7. TAX COMPLIANCE (Nepal IRD)
-- ==============================================

-- Sales Register View
CREATE OR REPLACE VIEW tax.sales_register AS
SELECT 
    i.invoice_number,
    i.created_at as invoice_date,
    c.name as customer_name,
    c.pan_vat_number as customer_pan,
    i.sub_total as total_sales,
    i.taxable_amount,
    i.tax_amount as vat,
    i.grand_total,
    i.created_by
FROM sales.invoices i
LEFT JOIN sales.customers c ON i.customer_id = c.id
WHERE i.status != 'CANCELLED';

-- Purchase Register View
CREATE OR REPLACE VIEW tax.purchase_register AS
SELECT 
    g.vendor_invoice_number,
    g.received_date,
    v.name as vendor_name,
    v.pan_vat_number as vendor_pan,
    g.tax_amount as vat_input,
    g.grand_total
FROM purchases.grn g
JOIN purchases.purchase_orders po ON g.po_id = po.id
JOIN purchases.vendors v ON po.vendor_id = v.id;

-- ==============================================
-- SEED DATA (Basic Roles & Settings)
-- ==============================================
INSERT INTO auth_schema.roles (name, permissions) VALUES 
('Super Admin', '{"all": true}'),
('Manager', '{"inventory": true, "sales": true, "reports": true}'),
('Cashier', '{"sales": true}'),
('Storekeeper', '{"inventory": true, "purchases": true}');

-- Basic Accounts
INSERT INTO accounts.chart_of_accounts (code, name, type) VALUES
('1000', 'Assets', 'ASSET'),
('1001', 'Cash in Hand', 'ASSET'),
('1002', 'Bank Accounts', 'ASSET'),
('1003', 'Inventory Asset', 'ASSET'),
('1004', 'Accounts Receivable', 'ASSET'),
('2000', 'Liabilities', 'LIABILITY'),
('2001', 'Accounts Payable', 'LIABILITY'),
('2002', 'VAT Payable', 'LIABILITY'),
('3000', 'Equity', 'EQUITY'),
('4000', 'Sales Revenue', 'INCOME'),
('5000', 'Purchases', 'EXPENSE');
