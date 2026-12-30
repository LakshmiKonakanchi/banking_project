-- ============================================================================
-- Banking Data Engineering & AI Practice Project
-- schema.sql — run ONCE against a fresh database named banking_db.
--
-- This is intentionally the ONLY substantial SQL you'll write in this whole
-- project. Everything after this file is Python talking to these tables.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS bank;
SET search_path TO bank;

-- ---------------------------------------------------------------------------
-- 1. BRANCHES
-- ---------------------------------------------------------------------------
CREATE TABLE branches (
    branch_id        SERIAL PRIMARY KEY,
    branch_code      VARCHAR(10) UNIQUE NOT NULL,
    branch_name      VARCHAR(100) NOT NULL,
    city             VARCHAR(80),
    province_state   VARCHAR(80),
    country          VARCHAR(56) DEFAULT 'South Africa',
    opened_date      DATE,
    branch_type      VARCHAR(20) CHECK (branch_type IN ('retail','commercial','digital_hub'))
);

-- ---------------------------------------------------------------------------
-- 2. CUSTOMERS
-- ---------------------------------------------------------------------------
CREATE TABLE customers (
    customer_id      SERIAL PRIMARY KEY,
    national_id_hash VARCHAR(64) UNIQUE,            -- synthetic hash, never a real ID
    first_name       VARCHAR(60),
    last_name        VARCHAR(60),
    date_of_birth    DATE,
    gender           VARCHAR(20),
    email            VARCHAR(120),
    phone_number     VARCHAR(30),
    address_line1    VARCHAR(120),
    city             VARCHAR(80),
    province_state   VARCHAR(80),
    postal_code      VARCHAR(20),
    country          VARCHAR(56) DEFAULT 'South Africa',
    occupation       VARCHAR(80),
    annual_income    NUMERIC(14,2),
    customer_since   DATE,
    branch_id        INTEGER REFERENCES branches(branch_id),
    customer_segment VARCHAR(30),                    -- e.g. retail, private, sme (also computed later)
    is_active        BOOLEAN DEFAULT TRUE,
    created_at       TIMESTAMP DEFAULT now(),
    updated_at       TIMESTAMP DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- 3. PRODUCTS (account/card/loan product catalogue)
-- ---------------------------------------------------------------------------
CREATE TABLE products (
    product_id       SERIAL PRIMARY KEY,
    product_code     VARCHAR(20) UNIQUE NOT NULL,
    product_name     VARCHAR(100) NOT NULL,
    product_category VARCHAR(30) CHECK (product_category IN
                        ('current_account','savings_account','credit_card','personal_loan',
                         'home_loan','auto_loan','fixed_deposit')),
    interest_rate    NUMERIC(6,4),
    annual_fee       NUMERIC(10,2),
    currency         VARCHAR(3) DEFAULT 'ZAR',
    is_active        BOOLEAN DEFAULT TRUE
);

-- ---------------------------------------------------------------------------
-- 4. ACCOUNTS
-- ---------------------------------------------------------------------------
CREATE TABLE accounts (
    account_id       SERIAL PRIMARY KEY,
    account_number   VARCHAR(20) UNIQUE NOT NULL,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
    product_id       INTEGER NOT NULL REFERENCES products(product_id),
    branch_id        INTEGER REFERENCES branches(branch_id),
    account_status   VARCHAR(20) CHECK (account_status IN ('active','dormant','closed','frozen')),
    currency         VARCHAR(3) DEFAULT 'ZAR',
    opening_balance  NUMERIC(14,2),
    current_balance  NUMERIC(14,2),
    opened_date      DATE,
    closed_date      DATE,
    created_at       TIMESTAMP DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- 5. CARDS (credit + debit)
-- ---------------------------------------------------------------------------
CREATE TABLE cards (
    card_id          SERIAL PRIMARY KEY,
    card_number_hash VARCHAR(64) UNIQUE NOT NULL,   -- never store real PANs, even synthetic ones
    account_id       INTEGER NOT NULL REFERENCES accounts(account_id),
    product_id       INTEGER REFERENCES products(product_id),
    card_type        VARCHAR(20) CHECK (card_type IN ('debit','credit')),
    card_network     VARCHAR(20) CHECK (card_network IN ('visa','mastercard','amex')),
    credit_limit     NUMERIC(14,2),                 -- NULL for debit cards
    issue_date       DATE,
    expiry_date      DATE,
    card_status      VARCHAR(20) CHECK (card_status IN ('active','blocked','expired','lost_stolen'))
);

-- ---------------------------------------------------------------------------
-- 6. LOANS
-- ---------------------------------------------------------------------------
CREATE TABLE loans (
    loan_id          SERIAL PRIMARY KEY,
    account_id       INTEGER NOT NULL REFERENCES accounts(account_id),
    product_id       INTEGER NOT NULL REFERENCES products(product_id),
    principal_amount NUMERIC(14,2) NOT NULL,
    interest_rate    NUMERIC(6,4),
    term_months      INTEGER,
    origination_date DATE,
    maturity_date    DATE,
    loan_status      VARCHAR(20) CHECK (loan_status IN
                        ('current','delinquent_30','delinquent_60','delinquent_90plus',
                         'default','paid_off','written_off')),
    outstanding_balance NUMERIC(14,2)
);

-- ---------------------------------------------------------------------------
-- 7. LOAN PAYMENTS
-- ---------------------------------------------------------------------------
CREATE TABLE loan_payments (
    payment_id       SERIAL PRIMARY KEY,
    loan_id          INTEGER NOT NULL REFERENCES loans(loan_id),
    payment_date     DATE,
    scheduled_amount NUMERIC(14,2),
    paid_amount      NUMERIC(14,2),
    principal_component NUMERIC(14,2),
    interest_component  NUMERIC(14,2),
    days_late        INTEGER DEFAULT 0,
    payment_method   VARCHAR(30)
);

-- ---------------------------------------------------------------------------
-- 8. TRANSACTIONS (core account transactions incl. card + payment settlement)
-- ---------------------------------------------------------------------------
CREATE TABLE transactions (
    transaction_id   BIGSERIAL PRIMARY KEY,
    account_id       INTEGER NOT NULL REFERENCES accounts(account_id),
    card_id          INTEGER REFERENCES cards(card_id),        -- NULL for non-card transactions
    transaction_datetime TIMESTAMP NOT NULL,
    transaction_type VARCHAR(30) CHECK (transaction_type IN
                        ('deposit','withdrawal','pos_purchase','online_purchase','atm_withdrawal',
                         'transfer_in','transfer_out','fee','interest_credit','loan_repayment')),
    channel          VARCHAR(20) CHECK (channel IN
                        ('branch','atm','pos','mobile_app','internet_banking','call_center')),
    merchant_name    VARCHAR(120),
    merchant_category VARCHAR(60),
    amount           NUMERIC(14,2) NOT NULL,
    currency         VARCHAR(3) DEFAULT 'ZAR',
    balance_after    NUMERIC(14,2),
    country          VARCHAR(56),
    is_international BOOLEAN DEFAULT FALSE,
    status           VARCHAR(20) CHECK (status IN ('completed','pending','reversed','failed'))
);

-- ---------------------------------------------------------------------------
-- 9. FRAUD FLAGS
-- ---------------------------------------------------------------------------
CREATE TABLE fraud_flags (
    fraud_flag_id    SERIAL PRIMARY KEY,
    transaction_id   BIGINT NOT NULL REFERENCES transactions(transaction_id),
    flagged_at       TIMESTAMP DEFAULT now(),
    flag_source      VARCHAR(30) CHECK (flag_source IN ('rules_engine','ml_model','customer_report','manual_review')),
    fraud_score      NUMERIC(5,4),                  -- 0..1
    is_confirmed_fraud BOOLEAN,                       -- NULL = still under investigation
    investigation_notes TEXT,
    resolved_at      TIMESTAMP
);

-- ---------------------------------------------------------------------------
-- 10. KYC RECORDS
-- ---------------------------------------------------------------------------
CREATE TABLE kyc_records (
    kyc_id           SERIAL PRIMARY KEY,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
    verification_date DATE,
    id_document_type VARCHAR(30),
    id_verified      BOOLEAN,
    address_verified BOOLEAN,
    risk_rating      VARCHAR(20) CHECK (risk_rating IN ('low','medium','high')),
    pep_flag         BOOLEAN DEFAULT FALSE,          -- politically exposed person
    sanctions_checked BOOLEAN DEFAULT FALSE,
    next_review_date DATE,
    kyc_status       VARCHAR(20) CHECK (kyc_status IN ('verified','pending','expired','rejected'))
);

-- ---------------------------------------------------------------------------
-- 11. DIGITAL BANKING LOGINS
-- ---------------------------------------------------------------------------
CREATE TABLE digital_banking_logins (
    login_id         BIGSERIAL PRIMARY KEY,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
    login_datetime   TIMESTAMP NOT NULL,
    channel          VARCHAR(20) CHECK (channel IN ('mobile_app','internet_banking')),
    device_type      VARCHAR(30),
    ip_address       VARCHAR(45),
    login_country    VARCHAR(56),
    login_status     VARCHAR(20) CHECK (login_status IN ('success','failed_password','failed_otp','blocked')),
    session_duration_seconds INTEGER
);

-- ---------------------------------------------------------------------------
-- 12. CUSTOMER ACTIVITY EVENTS (app/web click-stream style events)
-- ---------------------------------------------------------------------------
CREATE TABLE customer_activity_events (
    event_id         BIGSERIAL PRIMARY KEY,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
    event_datetime   TIMESTAMP NOT NULL,
    event_type       VARCHAR(50) CHECK (event_type IN
                        ('viewed_statement','updated_profile','applied_for_product','opened_dispute',
                         'contacted_support','downloaded_app','closed_account_request','viewed_offer')),
    channel          VARCHAR(20),
    metadata_json    JSONB
);

-- ---------------------------------------------------------------------------
-- Indexes for realistic query performance practice (used in Phase 5 & 14)
-- ---------------------------------------------------------------------------
CREATE INDEX idx_accounts_customer_id ON accounts(customer_id);
CREATE INDEX idx_transactions_account_id ON transactions(account_id);
CREATE INDEX idx_transactions_datetime ON transactions(transaction_datetime);
CREATE INDEX idx_loans_account_id ON loans(account_id);
CREATE INDEX idx_loan_payments_loan_id ON loan_payments(loan_id);
CREATE INDEX idx_fraud_flags_transaction_id ON fraud_flags(transaction_id);
CREATE INDEX idx_activity_customer_id ON customer_activity_events(customer_id);
CREATE INDEX idx_logins_customer_id ON digital_banking_logins(customer_id);

-- ---------------------------------------------------------------------------
-- NOTE ON DATA QUALITY: this schema itself is intentionally "clean" (has FKs,
-- CHECK constraints). The messy, invalid, duplicate, and outlier data you'll
-- practise cleaning is generated by data_generation/generate_data.py and
-- written BOTH into these clean Postgres tables (as a "gold-ish" source you
-- can trust structurally) AND into raw CSV/JSON files in data/raw/ that
-- deliberately violate these constraints (missing FKs, bad enums, negative
-- balances, duplicate PKs) — those raw files are what you ingest and clean
-- in Phases 5 and 6, exactly like a real "raw landing zone" in a lake.
-- ---------------------------------------------------------------------------
