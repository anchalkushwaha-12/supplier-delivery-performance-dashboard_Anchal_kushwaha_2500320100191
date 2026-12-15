-- Oracle Star-Schema DDL for Project #26: Supplier Delivery Performance Dashboard
-- Run first in Oracle SQL Developer before output/insert_data.sql

CREATE TABLE suppliers (
    supplier_id    NUMBER PRIMARY KEY,
    supplier_name  VARCHAR2(80) NOT NULL,
    region         VARCHAR2(20) NOT NULL,
    tier           VARCHAR2(20) NOT NULL,
    sla_lead_days  NUMBER NOT NULL CHECK (sla_lead_days > 0)
);

CREATE TABLE items (
    item_id        NUMBER PRIMARY KEY,
    item_name      VARCHAR2(80) NOT NULL,
    category       VARCHAR2(30) NOT NULL,
    unit_cost      NUMBER(10, 2) NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE purchase_orders (
    po_id                 NUMBER PRIMARY KEY,
    order_date            DATE NOT NULL,
    promised_date         DATE NOT NULL,
    actual_delivery_date  DATE NOT NULL,
    supplier_id           NUMBER NOT NULL REFERENCES suppliers(supplier_id),
    item_id               NUMBER NOT NULL REFERENCES items(item_id),
    ordered_qty           NUMBER NOT NULL CHECK (ordered_qty > 0),
    received_qty          NUMBER NOT NULL CHECK (received_qty >= 0),
    unit_cost             NUMBER(10, 2) NOT NULL CHECK (unit_cost > 0),
    po_value              NUMBER(14, 2) NOT NULL,
    received_value        NUMBER(14, 2) NOT NULL,
    delay_days            NUMBER NOT NULL,
    is_early              NUMBER(1) NOT NULL CHECK (is_early IN (0, 1)),
    is_on_time            NUMBER(1) NOT NULL CHECK (is_on_time IN (0, 1)),
    is_in_full            NUMBER(1) NOT NULL CHECK (is_in_full IN (0, 1)),
    is_otif               NUMBER(1) NOT NULL CHECK (is_otif IN (0, 1)),
    CONSTRAINT chk_po_qty_cap CHECK (received_qty <= ordered_qty),
    CONSTRAINT chk_po_dates CHECK (actual_delivery_date >= order_date)
);

CREATE TABLE quarantine_deliveries (
    audit_id              NUMBER PRIMARY KEY,
    po_id                 NUMBER,
    order_date            VARCHAR2(30),
    promised_date         VARCHAR2(30),
    actual_delivery_date  VARCHAR2(30),
    supplier_id           NUMBER,
    item_id               NUMBER,
    ordered_qty           NUMBER,
    received_qty          NUMBER,
    quarantine_reason     VARCHAR2(60) NOT NULL
);
