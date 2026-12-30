-- ============================================================
-- Banking Python Practice Project — PostgreSQL Schema
-- PostgreSQL is ONLY a data source/target. Keep this file boring.
-- ============================================================
DROP SCHEMA IF EXISTS bank CASCADE;
CREATE SCHEMA bank;
SET search_path TO bank;

CREATE TABLE branches (
    branch_id       SERIAL PRIMARY KEY,
    branch_code     VARCHAR(10) UNIQUE NOT NULL,
    branch_name     VARCHAR(100) NOT NULL,
    city            VARCHAR(60),
    province        VARCHAR(60),
    country         VARCHAR(60) DEFAULT 'South Africa',
    opened_date     DATE,
    is_active       BOOLEAN DEFAULT TRUE
);

CREATE TABLE customers (
    customer_id     SERIAL PRIMARY KEY,
    national_id     VARCHAR(20) UNIQUE,           -- synthetic, some NULL/dup for cleaning practice
    first_name      VARCHAR(60),
    last_name       VARCHAR(60),
    email           VARCHAR(120),
    phone           VARCHAR(30),
    date_of_birth   DATE,
    gender          VARCHAR(20),
    marital_status  VARCHAR(20),
    employment_status VARCHAR(30),
    annual_income   NUMERIC(14,2),
    address_line1   VARCHAR(120),
    city            VARCHAR(60),
    province        VARCHAR(60),
    country         VARCHAR(60) DEFAULT 'South Africa',
    branch_id       INT REFERENCES branches(branch_id),
    customer_since  DATE,
    risk_rating     VARCHAR(20),                  -- LOW/MEDIUM/HIGH, some invalid values seeded
    created_at      TIMESTAMP DEFAULT now(),
    updated_at      TIMESTAMP DEFAULT now()
);

CREATE TABLE kyc_records (
    kyc_id          SERIAL PRIMARY KEY,
    customer_id     INT REFERENCES customers(customer_id),
    id_type         VARCHAR(30),
    id_number       VARCHAR(40),
    id_verified     BOOLEAN,
    address_verified BOOLEAN,
    pep_flag        BOOLEAN DEFAULT FALSE,         -- politically exposed person
    sanctions_flag  BOOLEAN DEFAULT FALSE,
    verification_date DATE,
    kyc_status      VARCHAR(20),                   -- PENDING/VERIFIED/REJECTED/EXPIRED
    next_review_date DATE
);

CREATE TABLE products (
    product_id      SERIAL PRIMARY KEY,
    product_code    VARCHAR(20) UNIQUE,
    product_name    VARCHAR(100),
    product_type    VARCHAR(30),                   -- SAVINGS/CHEQUE/CREDIT_CARD/LOAN/FX
    interest_rate   NUMERIC(6,4),
    monthly_fee     NUMERIC(8,2),
    is_active       BOOLEAN DEFAULT TRUE
);

CREATE TABLE accounts (
    account_id      SERIAL PRIMARY KEY,
    account_number  VARCHAR(20) UNIQUE,
    customer_id     INT REFERENCES customers(customer_id),
    product_id      INT REFERENCES products(product_id),
    branch_id       INT REFERENCES branches(branch_id),
    account_type    VARCHAR(30),
    currency        VARCHAR(5) DEFAULT 'ZAR',
    balance         NUMERIC(16,2),
    status          VARCHAR(20),                   -- ACTIVE/DORMANT/CLOSED/FROZEN
    opened_date     DATE,
    closed_date     DATE
);

CREATE TABLE transactions (
    transaction_id   BIGSERIAL PRIMARY KEY,
    account_id       INT REFERENCES accounts(account_id),
    transaction_date TIMESTAMP,
    transaction_type VARCHAR(30),                  -- DEBIT/CREDIT/TRANSFER/ATM/POS/EFT
    channel          VARCHAR(30),                   -- BRANCH/ATM/ONLINE/MOBILE/POS
    amount           NUMERIC(16,2),
    currency         VARCHAR(5) DEFAULT 'ZAR',
    merchant_name    VARCHAR(120),
    merchant_category VARCHAR(60),
    counterparty_account VARCHAR(20),
    description      VARCHAR(200),
    is_flagged       BOOLEAN DEFAULT FALSE
);

CREATE TABLE loans (
    loan_id         SERIAL PRIMARY KEY,
    customer_id     INT REFERENCES customers(customer_id),
    loan_type       VARCHAR(30),                    -- PERSONAL/HOME/VEHICLE/STUDENT
    principal_amount NUMERIC(16,2),
    interest_rate   NUMERIC(6,4),
    term_months     INT,
    monthly_installment NUMERIC(12,2),
    start_date      DATE,
    end_date        DATE,
    outstanding_balance NUMERIC(16,2),
    status          VARCHAR(20),                    -- ACTIVE/PAID_OFF/DEFAULTED/RESTRUCTURED
    days_past_due   INT DEFAULT 0
);

CREATE TABLE credit_cards (
    card_id         SERIAL PRIMARY KEY,
    customer_id     INT REFERENCES customers(customer_id),
    account_id      INT REFERENCES accounts(account_id),
    card_number_masked VARCHAR(20),
    card_type       VARCHAR(20),                    -- VISA/MASTERCARD
    credit_limit    NUMERIC(12,2),
    current_balance NUMERIC(12,2),
    issue_date      DATE,
    expiry_date     DATE,
    status          VARCHAR(20)                     -- ACTIVE/BLOCKED/EXPIRED
);

CREATE TABLE payments (
    payment_id      SERIAL PRIMARY KEY,
    loan_id         INT REFERENCES loans(loan_id),
    card_id         INT REFERENCES credit_cards(card_id),
    account_id      INT REFERENCES accounts(account_id),
    payment_date    DATE,
    amount          NUMERIC(12,2),
    payment_method  VARCHAR(30),
    status          VARCHAR(20)                     -- COMPLETED/FAILED/PENDING/REVERSED
);

CREATE TABLE fraud_cases (
    fraud_id        SERIAL PRIMARY KEY,
    transaction_id  BIGINT REFERENCES transactions(transaction_id),
    customer_id     INT REFERENCES customers(customer_id),
    case_opened_date DATE,
    fraud_type      VARCHAR(40),                    -- CARD_NOT_PRESENT/ACCOUNT_TAKEOVER/PHISHING
    status          VARCHAR(20),                    -- OPEN/CONFIRMED/FALSE_POSITIVE/CLOSED
    amount_disputed NUMERIC(14,2),
    resolution_date DATE,
    notes           VARCHAR(300)
);

CREATE TABLE digital_banking_sessions (
    session_id      BIGSERIAL PRIMARY KEY,
    customer_id     INT REFERENCES customers(customer_id),
    channel         VARCHAR(20),                    -- WEB/MOBILE_APP
    login_time      TIMESTAMP,
    logout_time     TIMESTAMP,
    device_type     VARCHAR(30),
    ip_address      VARCHAR(45),
    login_success   BOOLEAN,
    otp_used        BOOLEAN
);

CREATE TABLE customer_activity_log (
    activity_id     BIGSERIAL PRIMARY KEY,
    customer_id     INT REFERENCES customers(customer_id),
    activity_type   VARCHAR(40),                    -- LOGIN/STATEMENT_VIEW/CARD_BLOCK/COMPLAINT/PROD_INQUIRY
    activity_date   TIMESTAMP,
    channel         VARCHAR(30),
    details         VARCHAR(200)
);

-- Helpful indexes (kept minimal on purpose — SQL is not the focus)
CREATE INDEX idx_accounts_customer ON accounts(customer_id);
CREATE INDEX idx_txn_account ON transactions(account_id);
CREATE INDEX idx_txn_date ON transactions(transaction_date);
CREATE INDEX idx_loans_customer ON loans(customer_id);
CREATE INDEX idx_cards_customer ON credit_cards(customer_id);
