# Shop App Database Schema

## 1. Customers
- customer_id (PK)
- name
- email
- created_at

## 2. Products
- product_id (PK)
- name
- category
- price
- stock_quantity

## 3. Orders
- order_id (PK)
- customer_id (FK)
- order_date
- status

## 4. Order Items
- order_item_id (PK)
- order_id (FK)
- product_id (FK)
- quantity
- unit_price

## Relationships
- Customers 1:M Orders
- Orders 1:M Order Items
- Products 1:M Order Items