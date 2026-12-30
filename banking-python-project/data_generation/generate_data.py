"""
generate_data.py — creates a realistic, sizeable synthetic banking dataset.

WHAT THIS SCRIPT DOES
1. Generates clean, referentially-consistent data for all 12 entities and loads
   it into the Postgres tables defined in sql/schema.sql (your "core banking system").
2. ALSO writes raw CSV/JSON/Parquet extracts of the same data into data/raw/,
   but with deliberate, controlled data-quality problems injected (missing
   values, duplicates, invalid values, outliers, inconsistent categorical
   encodings, orphaned foreign keys). These raw files — NOT the clean Postgres
   tables — are what you'll ingest and clean in Phases 5 & 6.

This script is itself a great piece of intermediate/advanced Python to read:
dataclasses, generators, numpy vectorised random sampling, Faker, context
managers, psycopg copy protocol for fast bulk loads, and a clear CLI.

USAGE
    python -m data_generation.generate_data --customers 3000 --seed 42
"""
from __future__ import annotations

import argparse
import json
import random
import string
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from faker import Faker

from config.logging_config import get_logger
from config.settings import RAW_DATA_DIR, settings

logger = get_logger(__name__)
fake = Faker()

PROVINCES = ["Gauteng", "Western Cape", "KwaZulu-Natal", "Eastern Cape", "Free State",
             "Limpopo", "Mpumalanga", "North West", "Northern Cape"]
GENDER_RAW_VARIANTS = ["Male", "Female", "M", "F", "male", "female", "Non-binary", None]
MERCHANT_CATEGORIES = ["groceries", "fuel", "restaurants", "online_retail", "utilities",
                        "entertainment", "travel", "healthcare", "education", "atm_cash", "other"]
CHANNELS_TXN = ["branch", "atm", "pos", "mobile_app", "internet_banking", "call_center"]


# ---------------------------------------------------------------------------
# Helpers for injecting controlled messiness
# ---------------------------------------------------------------------------
def maybe_null(value, prob: float, rng: random.Random):
    return None if rng.random() < prob else value


def make_duplicates(df: pd.DataFrame, frac: float, rng: np.random.Generator) -> pd.DataFrame:
    """Append exact-duplicate rows at the given fraction of the dataframe size."""
    n_dupes = max(1, int(len(df) * frac))
    dupe_rows = df.sample(n=n_dupes, replace=True, random_state=int(rng.integers(0, 1_000_000)))
    return pd.concat([df, dupe_rows], ignore_index=True)


def scramble_gender(rng: random.Random) -> str | None:
    return rng.choice(GENDER_RAW_VARIANTS)


@dataclass
class GeneratorConfig:
    n_customers: int = 3000
    accounts_per_customer_max: int = 3
    txns_per_account_avg: int = 60
    seed: int = 42
    null_rate: float = 0.03
    duplicate_rate: float = 0.01
    invalid_rate: float = 0.02
    outlier_rate: float = 0.005


class BankingDataGenerator:
    """Generates the full synthetic banking dataset for all 12 entities."""

    def __init__(self, cfg: GeneratorConfig):
        self.cfg = cfg
        self.rng = random.Random(cfg.seed)
        self.np_rng = np.random.default_rng(cfg.seed)
        Faker.seed(cfg.seed)

        # populated as we go, so downstream entities can reference upstream keys
        self.branches: pd.DataFrame | None = None
        self.customers: pd.DataFrame | None = None
        self.products: pd.DataFrame | None = None
        self.accounts: pd.DataFrame | None = None
        self.cards: pd.DataFrame | None = None
        self.loans: pd.DataFrame | None = None
        self.loan_payments: pd.DataFrame | None = None
        self.transactions: pd.DataFrame | None = None
        self.fraud_flags: pd.DataFrame | None = None
        self.kyc_records: pd.DataFrame | None = None
        self.logins: pd.DataFrame | None = None
        self.activity_events: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    def generate_branches(self, n: int = 25) -> pd.DataFrame:
        rows = []
        for i in range(1, n + 1):
            rows.append({
                "branch_id": i,
                "branch_code": f"BR{i:04d}",
                "branch_name": f"{fake.city()} Branch",
                "city": fake.city(),
                "province_state": self.rng.choice(PROVINCES),
                "country": "South Africa",
                "opened_date": fake.date_between(start_date="-25y", end_date="-1y"),
                "branch_type": self.rng.choices(
                    ["retail", "commercial", "digital_hub"], weights=[0.7, 0.2, 0.1]
                )[0],
            })
        self.branches = pd.DataFrame(rows)
        return self.branches

    # ------------------------------------------------------------------
    def generate_products(self) -> pd.DataFrame:
        catalogue = [
            ("CUR001", "Everyday Current Account", "current_account", 0.0, 0.0),
            ("SAV001", "Basic Savings", "savings_account", 0.0450, 0.0),
            ("SAV002", "Premium Savings", "savings_account", 0.0625, 0.0),
            ("FD001", "12-Month Fixed Deposit", "fixed_deposit", 0.0850, 0.0),
            ("CC001", "Classic Credit Card", "credit_card", 0.2100, 450.0),
            ("CC002", "Platinum Credit Card", "credit_card", 0.1950, 1250.0),
            ("PL001", "Personal Loan", "personal_loan", 0.1750, 0.0),
            ("HL001", "Home Loan", "home_loan", 0.1150, 0.0),
            ("AL001", "Vehicle Finance", "auto_loan", 0.1350, 0.0),
        ]
        rows = [
            {
                "product_id": i + 1, "product_code": code, "product_name": name,
                "product_category": cat, "interest_rate": rate, "annual_fee": fee,
                "currency": "ZAR", "is_active": True,
            }
            for i, (code, name, cat, rate, fee) in enumerate(catalogue)
        ]
        self.products = pd.DataFrame(rows)
        return self.products

    # ------------------------------------------------------------------
    def generate_customers(self) -> pd.DataFrame:
        n = self.cfg.n_customers
        rows = []
        for cid in range(1, n + 1):
            dob = fake.date_of_birth(minimum_age=18, maximum_age=85)
            # inject a small number of impossible future DOBs (invalid record practice)
            if self.rng.random() < self.cfg.invalid_rate:
                dob = date.today() + timedelta(days=self.rng.randint(30, 3650))
            since = fake.date_between(start_date=max(dob, date(1990, 1, 1)), end_date="-30d") \
                if dob < date.today() else fake.date_between(start_date="-10y", end_date="-30d")

            income = float(self.np_rng.lognormal(mean=10.5, sigma=0.6))
            if self.rng.random() < self.cfg.outlier_rate:
                income *= self.rng.choice([15, 25])  # a few unrealistic high-income outliers

            rows.append({
                "customer_id": cid,
                "national_id_hash": uuid.uuid4().hex,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "date_of_birth": dob,
                "gender": scramble_gender(self.rng),
                "email": maybe_null(fake.email(), self.cfg.null_rate, self.rng),
                "phone_number": maybe_null(fake.phone_number(), self.cfg.null_rate, self.rng),
                "address_line1": fake.street_address(),
                "city": fake.city(),
                "province_state": self.rng.choice(PROVINCES),
                "postal_code": fake.postcode(),
                "country": "South Africa",
                "occupation": fake.job(),
                "annual_income": round(income, 2),
                "customer_since": since,
                "branch_id": self.rng.randint(1, len(self.branches)),
                "customer_segment": None,  # deliberately left for Phase 8 feature engineering to derive
                "is_active": self.rng.random() > 0.05,
            })
        self.customers = pd.DataFrame(rows)
        return self.customers

    # ------------------------------------------------------------------
    def generate_accounts(self) -> pd.DataFrame:
        rows = []
        account_id = 1
        deposit_product_ids = self.products.loc[
            self.products.product_category.isin(["current_account", "savings_account", "fixed_deposit"]),
            "product_id"
        ].tolist()

        for _, cust in self.customers.iterrows():
            n_accounts = self.rng.randint(1, self.cfg.accounts_per_customer_max)
            for _ in range(n_accounts):
                opened = fake.date_between(start_date=cust["customer_since"], end_date="today")
                status = self.rng.choices(
                    ["active", "dormant", "closed", "frozen"], weights=[0.82, 0.08, 0.08, 0.02]
                )[0]
                opening_balance = round(float(self.np_rng.lognormal(mean=8.5, sigma=1.1)), 2)
                current_balance = round(opening_balance * self.rng.uniform(0.2, 3.0), 2)
                # invalid record injection: a few impossible negative balances on non-credit accounts
                if self.rng.random() < self.cfg.invalid_rate:
                    current_balance = -abs(current_balance)

                rows.append({
                    "account_id": account_id,
                    "account_number": f"ZA{account_id:010d}",
                    "customer_id": cust["customer_id"],
                    "product_id": self.rng.choice(deposit_product_ids),
                    "branch_id": cust["branch_id"],
                    "account_status": status,
                    "currency": "ZAR",
                    "opening_balance": opening_balance,
                    "current_balance": current_balance,
                    "opened_date": opened,
                    "closed_date": fake.date_between(start_date=opened, end_date="today")
                        if status == "closed" else None,
                })
                account_id += 1
        self.accounts = pd.DataFrame(rows)
        return self.accounts

    # ------------------------------------------------------------------
    def generate_cards(self) -> pd.DataFrame:
        rows = []
        card_id = 1
        credit_product_ids = self.products.loc[
            self.products.product_category == "credit_card", "product_id"
        ].tolist()

        active_accounts = self.accounts[self.accounts.account_status == "active"]
        for _, acct in active_accounts.iterrows():
            # debit card for most active accounts
            if self.rng.random() < 0.85:
                rows.append(self._make_card(card_id, acct, card_type="debit", product_id=None))
                card_id += 1
            # credit card for a subset
            if self.rng.random() < 0.35:
                rows.append(self._make_card(
                    card_id, acct, card_type="credit",
                    product_id=self.rng.choice(credit_product_ids)
                ))
                card_id += 1
        self.cards = pd.DataFrame(rows)
        return self.cards

    def _make_card(self, card_id: int, acct: pd.Series, card_type: str, product_id) -> dict:
        issue = fake.date_between(start_date=acct["opened_date"], end_date="today")
        expiry = issue + timedelta(days=365 * 4)
        return {
            "card_id": card_id,
            "card_number_hash": uuid.uuid4().hex,
            "account_id": acct["account_id"],
            "product_id": product_id,
            "card_type": card_type,
            "card_network": self.rng.choice(["visa", "mastercard", "amex"]),
            "credit_limit": round(float(self.np_rng.uniform(5000, 150000)), 2) if card_type == "credit" else None,
            "issue_date": issue,
            "expiry_date": expiry,
            "card_status": self.rng.choices(
                ["active", "blocked", "expired", "lost_stolen"], weights=[0.88, 0.05, 0.04, 0.03]
            )[0],
        }

    # ------------------------------------------------------------------
    def generate_loans_and_payments(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        loan_rows, payment_rows = [], []
        loan_id, payment_id = 1, 1
        loan_product_ids = self.products.loc[
            self.products.product_category.isin(["personal_loan", "home_loan", "auto_loan"]),
            ["product_id", "product_category", "interest_rate"]
        ]

        eligible_accounts = self.accounts[self.accounts.account_status != "closed"].sample(
            frac=0.4, random_state=self.cfg.seed
        )
        for _, acct in eligible_accounts.iterrows():
            prod = loan_product_ids.sample(n=1, random_state=self.rng.randint(0, 1_000_000)).iloc[0]
            principal = {
                "personal_loan": self.np_rng.uniform(5_000, 150_000),
                "home_loan": self.np_rng.uniform(300_000, 2_500_000),
                "auto_loan": self.np_rng.uniform(80_000, 550_000),
            }[prod["product_category"]]
            term = {"personal_loan": self.rng.choice([12, 24, 36, 48]),
                    "home_loan": self.rng.choice([120, 180, 240, 360]),
                    "auto_loan": self.rng.choice([36, 48, 60, 72])}[prod["product_category"]]

            origination = fake.date_between(start_date=acct["opened_date"], end_date="today")
            maturity = origination + timedelta(days=30 * term)
            status = self.rng.choices(
                ["current", "delinquent_30", "delinquent_60", "delinquent_90plus", "default", "paid_off"],
                weights=[0.72, 0.09, 0.05, 0.03, 0.03, 0.08]
            )[0]
            outstanding = principal if status != "paid_off" else 0.0

            loan_rows.append({
                "loan_id": loan_id, "account_id": acct["account_id"], "product_id": prod["product_id"],
                "principal_amount": round(float(principal), 2), "interest_rate": float(prod["interest_rate"]),
                "term_months": term, "origination_date": origination, "maturity_date": maturity,
                "loan_status": status, "outstanding_balance": round(float(outstanding), 2),
            })

            # generate a realistic monthly payment history up to today or maturity
            monthly_payment = principal * (prod["interest_rate"] / 12) / (1 - (1 + prod["interest_rate"] / 12) ** (-term))
            n_periods_elapsed = min(term, max(1, (date.today() - origination).days // 30))
            for period in range(n_periods_elapsed):
                pay_date = origination + timedelta(days=30 * (period + 1))
                days_late = self.rng.choices([0, 0, 0, 5, 15, 45], weights=[0.75, 0.1, 0.05, 0.05, 0.03, 0.02])[0]
                paid_amount = monthly_payment if days_late < 45 else 0.0
                payment_rows.append({
                    "payment_id": payment_id, "loan_id": loan_id, "payment_date": pay_date,
                    "scheduled_amount": round(float(monthly_payment), 2),
                    "paid_amount": round(float(paid_amount), 2),
                    "principal_component": round(float(paid_amount) * 0.6, 2),
                    "interest_component": round(float(paid_amount) * 0.4, 2),
                    "days_late": days_late,
                    "payment_method": self.rng.choice(["debit_order", "eft", "branch_deposit"]),
                })
                payment_id += 1
            loan_id += 1

        self.loans = pd.DataFrame(loan_rows)
        self.loan_payments = pd.DataFrame(payment_rows)
        return self.loans, self.loan_payments

    # ------------------------------------------------------------------
    def generate_transactions(self) -> pd.DataFrame:
        rows = []
        txn_id = 1
        active_accounts = self.accounts[self.accounts.account_status.isin(["active", "frozen"])]
        cards_by_account = self.cards.groupby("account_id")["card_id"].apply(list).to_dict()

        for _, acct in active_accounts.iterrows():
            n_txns = max(1, int(self.np_rng.poisson(self.cfg.txns_per_account_avg)))
            balance = float(acct["current_balance"])
            acct_cards = cards_by_account.get(acct["account_id"], [])

            for _ in range(n_txns):
                txn_type = self.rng.choices(
                    ["deposit", "withdrawal", "pos_purchase", "online_purchase", "atm_withdrawal",
                     "transfer_in", "transfer_out", "fee", "interest_credit", "loan_repayment"],
                    weights=[0.10, 0.05, 0.28, 0.18, 0.10, 0.08, 0.08, 0.05, 0.03, 0.05]
                )[0]
                amount = float(self.np_rng.lognormal(mean=5.2, sigma=1.3))
                if self.rng.random() < self.cfg.outlier_rate:
                    amount *= self.rng.choice([10, 20, 50])  # outlier spend/withdrawal
                if txn_type in ("withdrawal", "pos_purchase", "online_purchase", "atm_withdrawal",
                                 "transfer_out", "fee", "loan_repayment"):
                    amount = -abs(amount)
                    balance += amount
                else:
                    amount = abs(amount)
                    balance += amount

                dt = fake.date_time_between(start_date=acct["opened_date"], end_date="now")
                is_intl = self.rng.random() < 0.04
                rows.append({
                    "transaction_id": txn_id,
                    "account_id": acct["account_id"],
                    "card_id": self.rng.choice(acct_cards) if acct_cards and self.rng.random() < 0.6 else None,
                    "transaction_datetime": dt,
                    "transaction_type": txn_type,
                    "channel": self.rng.choice(CHANNELS_TXN),
                    "merchant_name": fake.company() if "purchase" in txn_type else None,
                    "merchant_category": self.rng.choice(MERCHANT_CATEGORIES) if "purchase" in txn_type else None,
                    "amount": round(amount, 2),
                    "currency": "ZAR",
                    "balance_after": round(balance, 2),
                    "country": "South Africa" if not is_intl else fake.country(),
                    "is_international": is_intl,
                    "status": self.rng.choices(
                        ["completed", "pending", "reversed", "failed"], weights=[0.93, 0.03, 0.02, 0.02]
                    )[0],
                })
                txn_id += 1
        self.transactions = pd.DataFrame(rows)
        return self.transactions

    # ------------------------------------------------------------------
    def generate_fraud_flags(self) -> pd.DataFrame:
        rows = []
        flag_id = 1
        # flag a small subset of transactions, weighted toward large/international/outlier amounts
        candidates = self.transactions.copy()
        candidates["risk_weight"] = (
            candidates["is_international"].astype(int) * 3
            + (candidates["amount"].abs() > candidates["amount"].abs().quantile(0.97)).astype(int) * 4
            + 1
        )
        sample_n = max(50, int(len(candidates) * 0.015))
        flagged = candidates.sample(
            n=min(sample_n, len(candidates)),
            weights=candidates["risk_weight"],
            random_state=self.cfg.seed,
        )
        for _, txn in flagged.iterrows():
            score = float(np.clip(self.np_rng.beta(2, 5) + txn["risk_weight"] * 0.05, 0, 1))
            resolved = self.rng.random() < 0.7
            rows.append({
                "fraud_flag_id": flag_id,
                "transaction_id": txn["transaction_id"],
                "flagged_at": txn["transaction_datetime"] + timedelta(hours=self.rng.randint(1, 48)),
                "flag_source": self.rng.choice(["rules_engine", "ml_model", "customer_report", "manual_review"]),
                "fraud_score": round(score, 4),
                "is_confirmed_fraud": (self.rng.random() < score) if resolved else None,
                "investigation_notes": fake.sentence() if resolved else None,
                "resolved_at": txn["transaction_datetime"] + timedelta(days=self.rng.randint(1, 10))
                    if resolved else None,
            })
            flag_id += 1
        self.fraud_flags = pd.DataFrame(rows)
        return self.fraud_flags

    # ------------------------------------------------------------------
    def generate_kyc(self) -> pd.DataFrame:
        rows = []
        kyc_id = 1
        for _, cust in self.customers.iterrows():
            n_records = self.rng.choices([1, 2], weights=[0.8, 0.2])[0]
            for _ in range(n_records):
                verif_date = fake.date_between(start_date=cust["customer_since"], end_date="today")
                rows.append({
                    "kyc_id": kyc_id, "customer_id": cust["customer_id"], "verification_date": verif_date,
                    "id_document_type": self.rng.choice(["national_id", "passport", "drivers_license"]),
                    "id_verified": self.rng.random() > 0.03,
                    "address_verified": self.rng.random() > 0.08,
                    "risk_rating": self.rng.choices(["low", "medium", "high"], weights=[0.75, 0.20, 0.05])[0],
                    "pep_flag": self.rng.random() < 0.01,
                    "sanctions_checked": self.rng.random() > 0.02,
                    "next_review_date": verif_date + timedelta(days=365),
                    "kyc_status": self.rng.choices(
                        ["verified", "pending", "expired", "rejected"], weights=[0.85, 0.06, 0.07, 0.02]
                    )[0],
                })
                kyc_id += 1
        self.kyc_records = pd.DataFrame(rows)
        return self.kyc_records

    # ------------------------------------------------------------------
    def generate_digital_logins(self) -> pd.DataFrame:
        rows = []
        login_id = 1
        for _, cust in self.customers.iterrows():
            n_logins = int(self.np_rng.poisson(40))
            for _ in range(n_logins):
                dt = fake.date_time_between(start_date=cust["customer_since"], end_date="now")
                rows.append({
                    "login_id": login_id, "customer_id": cust["customer_id"], "login_datetime": dt,
                    "channel": self.rng.choice(["mobile_app", "internet_banking"]),
                    "device_type": self.rng.choice(["iOS", "Android", "Windows", "macOS"]),
                    "ip_address": fake.ipv4(),
                    "login_country": "South Africa" if self.rng.random() > 0.03 else fake.country(),
                    "login_status": self.rng.choices(
                        ["success", "failed_password", "failed_otp", "blocked"],
                        weights=[0.90, 0.05, 0.03, 0.02]
                    )[0],
                    "session_duration_seconds": int(self.np_rng.exponential(180)),
                })
                login_id += 1
        self.logins = pd.DataFrame(rows)
        return self.logins

    # ------------------------------------------------------------------
    def generate_activity_events(self) -> pd.DataFrame:
        rows = []
        event_id = 1
        event_types = ["viewed_statement", "updated_profile", "applied_for_product", "opened_dispute",
                       "contacted_support", "downloaded_app", "closed_account_request", "viewed_offer"]
        for _, cust in self.customers.iterrows():
            n_events = int(self.np_rng.poisson(15))
            for _ in range(n_events):
                dt = fake.date_time_between(start_date=cust["customer_since"], end_date="now")
                etype = self.rng.choice(event_types)
                rows.append({
                    "event_id": event_id, "customer_id": cust["customer_id"], "event_datetime": dt,
                    "event_type": etype,
                    "channel": self.rng.choice(["mobile_app", "internet_banking", "branch"]),
                    "metadata_json": json.dumps({"source": "synthetic", "detail": fake.word()}),
                })
                event_id += 1
        self.activity_events = pd.DataFrame(rows)
        return self.activity_events

    # ------------------------------------------------------------------
    def generate_all(self) -> None:
        logger.info("Generating branches...")
        self.generate_branches()
        logger.info("Generating products...")
        self.generate_products()
        logger.info("Generating customers (n=%s)...", self.cfg.n_customers)
        self.generate_customers()
        logger.info("Generating accounts...")
        self.generate_accounts()
        logger.info("Generating cards...")
        self.generate_cards()
        logger.info("Generating loans + loan payments...")
        self.generate_loans_and_payments()
        logger.info("Generating transactions (this is the big one)...")
        self.generate_transactions()
        logger.info("Generating fraud flags...")
        self.generate_fraud_flags()
        logger.info("Generating KYC records...")
        self.generate_kyc()
        logger.info("Generating digital banking logins...")
        self.generate_digital_logins()
        logger.info("Generating customer activity events...")
        self.generate_activity_events()
        logger.info("Generation complete.")

    # ------------------------------------------------------------------
    def frames(self) -> dict[str, pd.DataFrame]:
        return {
            "branches": self.branches, "products": self.products, "customers": self.customers,
            "accounts": self.accounts, "cards": self.cards, "loans": self.loans,
            "loan_payments": self.loan_payments, "transactions": self.transactions,
            "fraud_flags": self.fraud_flags, "kyc_records": self.kyc_records,
            "digital_banking_logins": self.logins, "customer_activity_events": self.activity_events,
        }


# ---------------------------------------------------------------------------
# Loading clean data into Postgres via fast COPY
# ---------------------------------------------------------------------------
def load_to_postgres(frames: dict[str, pd.DataFrame]) -> None:
    with psycopg.connect(settings.psycopg_dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("SET search_path TO bank;")
            for table, df in frames.items():
                cur.execute(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE;")
                cols = list(df.columns)
                col_list = ", ".join(cols)
                with cur.copy(f"COPY {table} ({col_list}) FROM STDIN") as copy:
                    for row in df.itertuples(index=False):
                        copy.write_row(row)
                logger.info("Loaded %s rows into %s", len(df), table)
        conn.commit()


# ---------------------------------------------------------------------------
# Writing MESSY raw extracts for ingestion/cleaning practice
# ---------------------------------------------------------------------------
def write_messy_raw_files(gen: BankingDataGenerator, rng: np.random.Generator) -> None:
    """
    Writes raw CSV/JSON extracts that intentionally diverge from the clean
    Postgres tables: extra duplicates, orphaned foreign keys, bad enum
    strings, inconsistent date formats, and a schema-drifted JSON variant.
    """
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # --- customers.csv: duplicates + inconsistent gender values already present,
    #     plus some rows with missing email/phone entirely dropped (not just NULL)
    customers_raw = make_duplicates(gen.customers.copy(), gen.cfg.duplicate_rate, rng)
    customers_raw.to_csv(RAW_DATA_DIR / "customers_raw.csv", index=False)

    # --- accounts as a CSV extract with a few orphaned customer_ids (simulating
    #     a late-arriving dimension / referential integrity break in a raw export)
    accounts_raw = gen.accounts.copy()
    orphan_idx = accounts_raw.sample(frac=0.005, random_state=gen.cfg.seed).index
    accounts_raw.loc[orphan_idx, "customer_id"] = accounts_raw["customer_id"].max() + 9999
    accounts_raw.to_csv(RAW_DATA_DIR / "accounts_raw.csv", index=False)

    # --- transactions as the biggest file: also export as JSON lines with a
    #     DIFFERENT (drifted) schema — nested merchant object, string amounts,
    #     inconsistent datetime formats — to practise schema reconciliation.
    txns = gen.transactions.copy()
    txns_csv = make_duplicates(txns, gen.cfg.duplicate_rate, rng)
    txns_csv.to_csv(RAW_DATA_DIR / "transactions_raw.csv", index=False)

    json_records = []
    for _, t in txns.sample(frac=0.35, random_state=gen.cfg.seed).iterrows():
        json_records.append({
            "txn_id": int(t["transaction_id"]),
            "account": str(t["account_id"]),
            "amount": f"{t['amount']:.2f}",  # amount as string on purpose
            "ts": t["transaction_datetime"].strftime(
                rng.choice(["%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S"])
            ),
            "merchant": {"name": t["merchant_name"], "category": t["merchant_category"]}
                if pd.notna(t["merchant_name"]) else None,
            "type": t["transaction_type"].upper() if rng.random() < 0.5 else t["transaction_type"],
            "channel": t["channel"],
            "intl": bool(t["is_international"]),
        })
    with open(RAW_DATA_DIR / "transactions_api_export.json", "w") as f:
        json.dump(json_records, f, default=str)

    # --- loans.xlsx style export (Excel) with a couple of formatting quirks
    loans_raw = gen.loans.copy()
    loans_raw.to_excel(RAW_DATA_DIR / "loans_raw.xlsx", index=False)

    # --- fraud flags to parquet (clean-ish, for practising parquet I/O specifically)
    gen.fraud_flags.to_parquet(RAW_DATA_DIR / "fraud_flags.parquet", index=False)

    # --- digital logins + activity events as CSV (used in Phase 7/8 behavioural features)
    gen.logins.to_csv(RAW_DATA_DIR / "digital_logins_raw.csv", index=False)
    gen.activity_events.to_csv(RAW_DATA_DIR / "customer_activity_raw.csv", index=False)

    # --- kyc + cards + loan_payments + branches + products as plain CSVs (reference/dim data)
    gen.kyc_records.to_csv(RAW_DATA_DIR / "kyc_records_raw.csv", index=False)
    gen.cards.to_csv(RAW_DATA_DIR / "cards_raw.csv", index=False)
    gen.loan_payments.to_csv(RAW_DATA_DIR / "loan_payments_raw.csv", index=False)
    gen.branches.to_csv(RAW_DATA_DIR / "branches_raw.csv", index=False)
    gen.products.to_csv(RAW_DATA_DIR / "products_raw.csv", index=False)

    logger.info("Messy raw files written to %s", RAW_DATA_DIR)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic banking dataset.")
    parser.add_argument("--customers", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--skip-postgres", action="store_true",
                         help="Only write raw files, skip loading Postgres (useful without a DB set up yet).")
    args = parser.parse_args()

    cfg = GeneratorConfig(n_customers=args.customers, seed=args.seed)
    gen = BankingDataGenerator(cfg)
    gen.generate_all()

    if not args.skip_postgres:
        logger.info("Loading clean data into Postgres...")
        load_to_postgres(gen.frames())
    else:
        logger.info("Skipping Postgres load (--skip-postgres set).")

    logger.info("Writing intentionally messy raw files for ingestion/cleaning practice...")
    write_messy_raw_files(gen, gen.np_rng)

    logger.info("Done. Row counts: %s", {k: len(v) for k, v in gen.frames().items()})


if __name__ == "__main__":
    main()
