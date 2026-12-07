-- Sample E-Commerce Schema & Seed Data for analytics_db (MariaDB 10.4+ / MySQL 8.0+)
CREATE DATABASE IF NOT EXISTS analytics_db;
USE analytics_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS order_reviews;
DROP TABLE IF EXISTS order_payments;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    customer_unique_id VARCHAR(32) NOT NULL,
    customer_city VARCHAR(100) NOT NULL,
    customer_state CHAR(2) NOT NULL,
    email VARCHAR(150) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE products (
    product_id VARCHAR(32) PRIMARY KEY,
    product_category_name VARCHAR(100) NOT NULL,
    product_weight_g INT NOT NULL,
    product_length_cm INT NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE orders (
    order_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL,
    order_status VARCHAR(32) NOT NULL,
    order_purchase_timestamp DATETIME NOT NULL,
    order_delivered_customer_date DATETIME NULL,
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE order_items (
    order_id VARCHAR(32) NOT NULL,
    order_item_id INT NOT NULL,
    product_id VARCHAR(32) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    freight_value DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id),
    CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES orders(order_id),
    CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES products(product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE order_payments (
    order_id VARCHAR(32) NOT NULL,
    payment_sequential INT NOT NULL,
    payment_type VARCHAR(32) NOT NULL,
    payment_installments INT NOT NULL,
    payment_value DECIMAL(10, 2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential),
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES orders(order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE order_reviews (
    review_id VARCHAR(32) PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL,
    review_score INT NOT NULL,
    review_creation_date DATETIME NOT NULL,
    CONSTRAINT fk_reviews_order FOREIGN KEY (order_id) REFERENCES orders(order_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO customers (customer_id, customer_unique_id, customer_city, customer_state, email) VALUES
('c001', 'u001', 'sao paulo', 'SP', 'ana.silva@example.com'),
('c002', 'u002', 'rio de janeiro', 'RJ', 'bruno.costa@example.com'),
('c003', 'u003', 'belo horizonte', 'MG', 'carla.dias@example.com'),
('c004', 'u004', 'sao paulo', 'SP', 'daniel.lima@example.com'),
('c005', 'u005', 'salvador', 'BA', 'eduarda.reis@example.com'),
('c006', 'u006', 'porto alegre', 'RS', 'felipe.melo@example.com'),
('c007', 'u001', 'sao paulo', 'SP', 'ana.silva@example.com'),
('c008', 'u007', 'curitiba', 'PR', 'gabriela.nunes@example.com'),
('c009', 'u008', 'campinas', 'SP', 'henrique.alves@example.com'),
('c010', 'u009', 'niteroi', 'RJ', 'isabela.rocha@example.com');

INSERT INTO products (product_id, product_category_name, product_weight_g, product_length_cm) VALUES
('p001', 'electronics', 1200, 30),
('p002', 'computers_accessories', 850, 25),
('p003', 'furniture_decor', 4500, 60),
('p004', 'bed_bath_table', 1500, 40),
('p005', 'health_beauty', 400, 18),
('p006', 'sports_leisure', 2100, 45),
('p007', 'electronics', 950, 22),
('p008', 'watches_gifts', 300, 15);

INSERT INTO orders (order_id, customer_id, order_status, order_purchase_timestamp, order_delivered_customer_date) VALUES
('o001', 'c001', 'delivered', '2017-10-05 10:15:00', '2017-10-12 14:30:00'),
('o002', 'c002', 'delivered', '2017-11-18 16:40:00', '2017-11-26 11:00:00'),
('o003', 'c003', 'delivered', '2017-12-03 09:20:00', '2017-12-11 18:10:00'),
('o004', 'c004', 'delivered', '2018-01-14 13:05:00', '2018-01-20 15:45:00'),
('o005', 'c005', 'canceled',  '2018-02-09 20:10:00', NULL),
('o006', 'c006', 'delivered', '2018-03-22 11:50:00', '2018-03-30 09:15:00'),
('o007', 'c007', 'delivered', '2018-04-11 17:25:00', '2018-04-16 12:00:00'),
('o008', 'c008', 'delivered', '2018-05-19 08:30:00', '2018-05-27 16:40:00'),
('o009', 'c009', 'shipped',   '2018-06-07 14:55:00', NULL),
('o010', 'c010', 'delivered', '2018-07-15 19:00:00', '2018-07-22 10:20:00'),
('o011', 'c001', 'delivered', '2018-08-02 12:10:00', '2018-08-08 13:30:00'),
('o012', 'c004', 'canceled',  '2018-02-25 15:40:00', NULL);

INSERT INTO order_items (order_id, order_item_id, product_id, price, freight_value) VALUES
('o001', 1, 'p001', 599.90, 24.50),
('o001', 2, 'p002', 149.90, 15.00),
('o002', 1, 'p003', 320.00, 42.00),
('o003', 1, 'p004', 180.00, 19.50),
('o004', 1, 'p001', 620.00, 22.00),
('o004', 2, 'p005', 85.00, 12.00),
('o004', 3, 'p005', 85.00, 12.00),
('o004', 4, 'p008', 240.00, 14.00),
('o005', 1, 'p006', 210.00, 28.00),
('o006', 1, 'p007', 450.00, 21.00),
('o007', 1, 'p002', 175.00, 14.50),
('o008', 1, 'p003', 340.00, 39.00),
('o009', 1, 'p008', 290.00, 16.00),
('o010', 1, 'p006', 230.00, 25.00),
('o011', 1, 'p001', 610.00, 20.00),
('o012', 1, 'p004', 160.00, 18.00);

INSERT INTO order_payments (order_id, payment_sequential, payment_type, payment_installments, payment_value) VALUES
('o001', 1, 'credit_card', 3, 789.30),
('o002', 1, 'boleto',      1, 362.00),
('o003', 1, 'credit_card', 2, 199.50),
('o004', 1, 'credit_card', 5, 1090.00),
('o005', 1, 'boleto',      1, 238.00),
('o006', 1, 'credit_card', 3, 471.00),
('o007', 1, 'voucher',     1, 189.50),
('o008', 1, 'debit_card',  1, 379.00),
('o009', 1, 'credit_card', 2, 306.00),
('o010', 1, 'credit_card', 2, 255.00),
('o011', 1, 'credit_card', 4, 630.00),
('o012', 1, 'boleto',      1, 178.00);

INSERT INTO order_reviews (review_id, order_id, review_score, review_creation_date) VALUES
('r001', 'o001', 5, '2017-10-13 09:00:00'),
('r002', 'o002', 3, '2017-11-27 10:00:00'),
('r003', 'o003', 4, '2017-12-12 11:00:00'),
('r004', 'o004', 5, '2018-01-21 12:00:00'),
('r005', 'o005', 1, '2018-02-11 13:00:00'),
('r006', 'o006', 4, '2018-03-31 14:00:00'),
('r007', 'o007', 5, '2018-04-17 15:00:00'),
('r008', 'o008', 2, '2018-05-28 16:00:00'),
('r009', 'o009', 4, '2018-06-10 17:00:00'),
('r010', 'o010', 5, '2018-07-23 18:00:00'),
('r011', 'o011', 5, '2018-08-09 19:00:00'),
('r012', 'o012', 1, '2018-02-26 20:00:00');
