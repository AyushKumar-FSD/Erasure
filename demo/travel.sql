CREATE SCHEMA travel;
SET LOCAL search_path = travel;

CREATE TABLE customers (
    id int PRIMARY KEY, display_name text, email text, joined date NOT NULL
);
CREATE TABLE bookings (
    id int PRIMARY KEY, customer int REFERENCES customers, property text, arrival date,
    nights int, contact text, special_request text
);
CREATE TABLE guests (
    id int PRIMARY KEY, booking int REFERENCES bookings ON DELETE RESTRICT, guest_name text
);
CREATE TABLE receipts (
    ref text PRIMARY KEY, booking int REFERENCES bookings, paid_paise int, currency text
);
CREATE TABLE saved_stays (
    customer int REFERENCES customers, property text, PRIMARY KEY(customer, property)
);
CREATE TABLE alerts (
    id int PRIMARY KEY, customer int REFERENCES customers, destination text, email text
);
CREATE TABLE activity (
    id int PRIMARY KEY, customer int REFERENCES customers, event text, processed_at timestamptz
);
CREATE TABLE preferences (
    customer int PRIMARY KEY REFERENCES customers, language text, distance_unit text
);
CREATE TABLE partner_queue (id int PRIMARY KEY, contact text);

INSERT INTO customers VALUES
    (301,'Demo Guest A','pine+301@example.invalid','2022-07-20'),
    (302,'Demo Guest B','lake+302@example.invalid','2023-01-11'),
    (303,'Demo Guest C','peak+303@example.invalid','2022-06-20'),
    (304,'Demo Guest D','hill+304@example.invalid','2023-08-03');
INSERT INTO bookings VALUES
    (7101,301,'Pine Ridge Cabin','2024-05-11',3,'pine+301@example.invalid','Late arrival'),
    (7102,301,'The Glass House','2024-10-13',2,'pine+301@example.invalid','Extra blanket'),
    (7103,302,'Lakeview Lodge','2024-12-02',4,'lake+302@example.invalid','Quiet room'),
    (7104,303,'Cedar Retreat','2024-02-09',3,'peak+303@example.invalid','Window seat');
INSERT INTO guests VALUES (1,7101,'Demo Guest A'),(2,7101,'Demo Companion'),(3,7102,'Demo Guest A'),
    (4,7103,'Demo Guest B'),(5,7104,'Demo Guest C');
INSERT INTO receipts SELECT 'NS-' || id, id, nights * 320000, 'INR' FROM bookings;
INSERT INTO saved_stays VALUES (301,'Cedar Retreat'),(301,'Cloudbreak Lodge'),(302,'The Glass House'),
    (303,'Pine Ridge Cabin'),(304,'Hilltop Inn');
INSERT INTO alerts SELECT id, id, 'Himalayan foothills', email FROM customers;
INSERT INTO activity SELECT id, id, 'Account verification', joined::timestamptz FROM customers;
INSERT INTO activity VALUES (500,302,'New booking enquiry',CURRENT_TIMESTAMP);
INSERT INTO preferences SELECT id, 'English', 'km' FROM customers;
INSERT INTO partner_queue VALUES (70,'pine+301@example.invalid');
