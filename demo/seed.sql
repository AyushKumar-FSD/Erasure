CREATE SCHEMA wallet;
SET LOCAL search_path = wallet;

CREATE TABLE customers (
    id int PRIMARY KEY, display_name text, email text, phone text, joined date NOT NULL
);
CREATE TABLE kyc_checks (
    id int PRIMARY KEY, customer int REFERENCES customers, pan text, identity_number text
);
CREATE TABLE accounts (
    customer int REFERENCES customers, number int, nickname text,
    PRIMARY KEY(customer, number)
);
CREATE TABLE cards (
    id int PRIMARY KEY, holder int, account int, last_four text,
    FOREIGN KEY(holder, account) REFERENCES accounts ON DELETE RESTRICT
);
CREATE TABLE payments (
    id int PRIMARY KEY, payer int, account int, memo text, paise bigint NOT NULL,
    FOREIGN KEY(payer, account) REFERENCES accounts
);
CREATE TABLE journal (
    id int PRIMARY KEY, payment int NOT NULL REFERENCES payments ON DELETE RESTRICT,
    booked date NOT NULL, debit_paise bigint NOT NULL
);
CREATE FUNCTION forbid_rewrite() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'Accounting hold forbids journal changes'; END $$;
CREATE TRIGGER accounting_hold BEFORE UPDATE OR DELETE OR TRUNCATE ON journal
    FOR EACH STATEMENT EXECUTE FUNCTION forbid_rewrite();

CREATE TABLE invoices (
    number text PRIMARY KEY, payment int REFERENCES payments, tax_paise bigint NOT NULL
);
CREATE TABLE tickets (
    id int PRIMARY KEY, customer int REFERENCES customers, topic text, last_message int
);
CREATE TABLE messages (
    id int PRIMARY KEY, ticket int REFERENCES tickets ON DELETE RESTRICT,
    reply_to int REFERENCES messages, body text
);
ALTER TABLE tickets ADD FOREIGN KEY(last_message) REFERENCES messages DEFERRABLE;
CREATE TABLE sessions (
    id int PRIMARY KEY, customer int REFERENCES customers, device text
);
CREATE TABLE processing_log (
    id int PRIMARY KEY, customer int REFERENCES customers, event text, processed_at timestamptz
);
CREATE TABLE preferences (
    customer int PRIMARY KEY REFERENCES customers, currency text, paperless boolean
);
CREATE TABLE import_queue (batch int PRIMARY KEY, source text, raw_payload jsonb);

INSERT INTO customers VALUES
    (101, 'Demo Customer A', 'ash+101@example.invalid', '+91 60000 00000', '2022-01-20'),
    (102, 'Demo Customer B', 'birch+102@example.invalid', NULL, '2022-03-29'),
    (103, 'Demo Customer C', 'cedar+103@example.invalid', NULL, '2022-06-04');
INSERT INTO kyc_checks VALUES
    (1,101,'TESTX0000Z','2222 0000 0000'), (2,102,NULL,NULL), (3,103,NULL,NULL);
INSERT INTO accounts VALUES
    (101,1,'Rent'), (101,2,'Weekend'), (102,1,'Travel'), (103,1,'Bills');
INSERT INTO cards VALUES (1,101,1,'0011'), (2,101,2,'0022'), (3,102,1,'0033'), (4,103,1,'0044');
INSERT INTO payments VALUES
    (10,101,1,'April rent',1420000), (11,101,2,'Bike repair',42500),
    (12,101,2,'Bus pass',99000), (13,102,1,'Train seat',72300), (14,103,1,'Electricity',290000);
INSERT INTO journal SELECT id+500, id, DATE '2023-04-01'+id, paise FROM payments;
INSERT INTO invoices SELECT 'INV-23-' || id, id, round(paise * 0.18) FROM payments;
INSERT INTO tickets VALUES
    (51,101,'Card replacement',NULL), (52,102,'Refund',NULL), (53,103,'Export',NULL);
INSERT INTO messages VALUES
    (201,51,NULL,'Use ash+101@example.invalid for updates.'), (202,51,201,'Replacement ordered.'),
    (203,51,202,'Received.'), (204,52,NULL,'Payment reversed.'), (205,53,NULL,'Statement requested.');
UPDATE tickets SET last_message=CASE id WHEN 51 THEN 203 WHEN 52 THEN 204 ELSE 205 END;
INSERT INTO sessions VALUES (1,101,'Android'), (2,101,'Web'), (3,102,'Web'), (4,103,'Web');
INSERT INTO processing_log SELECT id, id, 'onboarding', joined::timestamptz FROM customers;
INSERT INTO preferences SELECT id, 'INR', true FROM customers;
INSERT INTO import_queue VALUES
    (1,'partner export','{"contact":"ash+101@example.invalid","tax_ref":"TESTX0000Z"}');
