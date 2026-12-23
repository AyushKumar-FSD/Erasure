CREATE SCHEMA shop;
SET LOCAL search_path = shop;

CREATE TABLE customers (
    id int PRIMARY KEY, display_name text, email text, joined date NOT NULL
);
CREATE TABLE addresses (
    id int PRIMARY KEY, customer int REFERENCES customers, label text, delivery_note text
);
CREATE TABLE orders (
    id int PRIMARY KEY, customer int REFERENCES customers, placed date,
    item text, total_paise int, recipient text, contact text
);
CREATE TABLE line_items (
    order_id int REFERENCES orders, position int, product text, quantity int,
    gift_message text, PRIMARY KEY (order_id, position)
);
CREATE TABLE invoices (
    number text PRIMARY KEY, order_id int REFERENCES orders ON DELETE RESTRICT, tax_paise int
);
CREATE TABLE saved_items (
    customer int REFERENCES customers, sku text, product text, PRIMARY KEY (customer, sku)
);
CREATE TABLE reviews (
    id int PRIMARY KEY, customer int REFERENCES customers, product text, stars int, comment text
);
CREATE TABLE newsletter (
    customer int PRIMARY KEY REFERENCES customers, email text, frequency text
);
CREATE TABLE store_settings (
    customer int PRIMARY KEY REFERENCES customers, currency text, language text
);
CREATE TABLE courier_export (batch int PRIMARY KEY, destination_email text);

INSERT INTO customers VALUES
    (201,'Demo Shopper A','linen+201@example.invalid','2022-08-05'),
    (202,'Demo Shopper B','birch+202@example.invalid','2023-05-18'),
    (203,'Demo Shopper C','oak+203@example.invalid','2023-11-09'),
    (204,'Demo Shopper D','reed+204@example.invalid','2024-04-10');
INSERT INTO addresses VALUES (1,201,'Home','Leave with the front desk'), (2,201,'Studio','Use the side door'),
    (3,202,'Work','Call on arrival'), (4,203,'Office','Deliver on weekdays');
INSERT INTO orders VALUES
    (8101,201,'2024-03-08','Orbit lamp + shade',489900,'Demo Shopper A','linen+201@example.invalid'),
    (8102,201,'2024-08-19','Oak tray',125000,'Demo Shopper A','linen+201@example.invalid'),
    (8103,202,'2024-04-11','Linen cushions',249800,'Demo Shopper B','birch+202@example.invalid'),
    (8104,203,'2024-05-29','Ceramic vase',175000,'Demo Shopper C','oak+203@example.invalid');
INSERT INTO line_items VALUES (8101,1,'Orbit lamp',1,'For the new studio'), (8101,2,'Amber shade',1,NULL),
    (8102,1,'Oak tray',1,'Enjoy the new kitchen'),(8103,1,'Linen cushion',2,NULL),
    (8104,1,'Ceramic vase',1,'Happy housewarming');
INSERT INTO invoices SELECT 'FM-' || id, id, round(total_paise * 0.18) FROM orders;
INSERT INTO saved_items VALUES (201,'LT12','Pillar candle'), (201,'VB33','Cobalt bowl'),
    (203,'LT15','Desk lamp'), (204,'TR10','Bamboo tray');
INSERT INTO reviews VALUES (1,201,'Orbit lamp',5,'Looks perfect on my desk'), (2,202,'Linen cushion',4,'Good fit');
INSERT INTO newsletter SELECT id, email, 'Weekly' FROM customers;
INSERT INTO store_settings SELECT id, 'INR', 'English' FROM customers;
INSERT INTO courier_export VALUES (90,'linen+201@example.invalid');
