#!/usr/bin/env python3
"""Generate synthetic cross-border fintech/bank data with realistic anomalies.

Outputs (all written to data/raw/):
  customers.csv       5,000 rows
  accounts.csv        7,500 rows
  transactions.csv  100,000 rows
  device_logs.csv    25,000 rows
  kdpa_consents.csv   5,000 rows

About 3.5% of transactions carry injected behavioral anomalies (no is_fraud label):
  1. Cross-border new-device velocity spikes       (1,200 txns / 300 incidents)
  2. CBK structuring / smurfing                    (1,750 txns / 250 accounts)
  3. Finacle maker-checker + dormant override      (  600 txns / 200 accounts)
  4. KDPA retention violations (customer-level, no extra txns)

Deterministic: SEED=42. Re-running reproduces identical outputs.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
rng = np.random.default_rng(SEED)
Faker.seed(SEED)
fake = Faker("en_KE")

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

NOW = datetime(2026, 12, 19, 12, 0, 0)
HISTORY_DAYS = 90

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------
COUNTRIES = ["KE", "TZ", "GB", "US"]
COUNTRY_WEIGHTS = [0.60, 0.15, 0.10, 0.15]
KYC_TIERS = ["TIER_1", "TIER_2", "TIER_3"]
KYC_WEIGHTS = [0.40, 0.35, 0.25]
SCHEMES = ["SBA", "CAA", "ODA"]
SCHEME_WEIGHTS = [0.55, 0.30, 0.15]
ACCOUNT_STATUSES = ["ACTIVE", "DORMANT", "FROZEN"]
STATUS_WEIGHTS = [0.85, 0.10, 0.05]
RAIL_TYPES = ["MPESA_WALLET", "CROSS_BORDER_FX", "FINACLE_EFT", "FINACLE_RTGS"]
RAIL_WEIGHTS = [0.40, 0.20, 0.30, 0.10]
CORRIDORS = ["DOMESTIC_KES", "USD_TO_KES", "GBP_TO_KES", "EUR_TO_TZS"]
CORRIDOR_WEIGHTS = [0.55, 0.20, 0.15, 0.10]
LAWFUL_BASES = ["CONTRACT", "LEGAL_OBLIGATION", "CONSENT"]
LAWFUL_WEIGHTS = [0.50, 0.30, 0.20]
FINACLE_USERS = [f"FIN_{i:03d}" for i in range(1, 51)]
FX_RATES = {
    "DOMESTIC_KES": 1.0,
    "USD_TO_KES": 129.0,
    "GBP_TO_KES": 163.0,
    "EUR_TO_TZS": 2850.0,
}
CURRENCY_BY_CORRIDOR = {
    "DOMESTIC_KES": "KES",
    "USD_TO_KES": "USD",
    "GBP_TO_KES": "GBP",
    "EUR_TO_TZS": "EUR",
}

# Row counts
N_CUSTOMERS = 5000
N_ACCOUNTS = 7500
N_TRANSACTIONS = 100000
N_DEVICE_LOGS = 25000
N_CONSENTS = 5000

# Anomaly budget (transactions)
N_CROSSBORDER_INCIDENTS = 300
CROSSBORDER_TXNS_PER_INCIDENT = 4
N_STRUCTURING_ACCOUNTS = 250
STRUCTURING_TXNS_PER_ACCOUNT = 7
N_MAKERCHECKER_ACCOUNTS = 200
MAKERCHECKER_TXNS_PER_ACCOUNT = 3

N_ANOMALY_TXNS = (
    N_CROSSBORDER_INCIDENTS * CROSSBORDER_TXNS_PER_INCIDENT
    + N_STRUCTURING_ACCOUNTS * STRUCTURING_TXNS_PER_ACCOUNT
    + N_MAKERCHECKER_ACCOUNTS * MAKERCHECKER_TXNS_PER_ACCOUNT
)
N_NORMAL_TXNS = N_TRANSACTIONS - N_ANOMALY_TXNS
N_KDPA_VIOLATION_CUSTOMERS = 200


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def rand_dt(start: datetime, end: datetime) -> datetime:
    delta = end - start
    return start + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def gen_national_id(country: str) -> str:
    if country == "KE":
        return str(random.randint(1000000, 99999999))
    if country == "TZ":
        return (
            f"{random.randint(1950, 2005)}"
            f"{random.randint(1, 12):02d}{random.randint(1, 28):02d}-"
            f"{random.randint(10000, 99999)}-"
            f"{random.randint(10000, 99999)}-"
            f"{random.randint(10, 99)}"
        )
    if country == "GB":
        letters = "ABCEGHJKLMNPRSTWXYZ"
        return (
            f"{random.choice(letters)}{random.choice(letters)}"
            f"{random.randint(100000, 999999)}"
            f"{random.choice('ABCD')}"
        )
    return f"{random.randint(100, 999)}-{random.randint(10, 99)}-{random.randint(1000, 9999)}"


def gen_phone(country: str) -> str:
    if country == "KE":
        return f"+254{random.choice(['7', '1'])}{random.randint(10000000, 99999999)}"
    if country == "TZ":
        return f"+255{random.choice(['7', '6'])}{random.randint(1000000, 9999999)}"
    if country == "GB":
        return f"+44{random.randint(1000000000, 9999999999)}"
    return f"+1{random.randint(2000000000, 9999999999)}"


def gen_currency_for_country(country: str) -> str:
    if country == "KE":
        return random.choices(["KES", "USD", "EUR"], weights=[0.85, 0.10, 0.05])[0]
    if country == "TZ":
        return random.choices(["TZS", "USD", "EUR"], weights=[0.85, 0.10, 0.05])[0]
    if country == "GB":
        return random.choices(["GBP", "EUR", "USD"], weights=[0.80, 0.15, 0.05])[0]
    return random.choices(["USD", "EUR", "GBP"], weights=[0.85, 0.10, 0.05])[0]


def gen_balance(currency: str) -> float:
    if currency == "KES":
        return round(min(float(rng.lognormal(10.5, 1.5)), 50_000_000), 2)
    if currency == "TZS":
        return round(min(float(rng.lognormal(11.5, 1.5)), 500_000_000), 2)
    return round(min(float(rng.lognormal(7.0, 1.5)), 100_000), 2)


def gen_txn_amount(corridor: str) -> float:
    currency = CURRENCY_BY_CORRIDOR[corridor]
    if currency == "KES":
        return round(min(float(rng.lognormal(10.2, 1.6)), 5_000_000), 2)
    if currency == "TZS":
        return round(min(float(rng.lognormal(11.2, 1.6)), 50_000_000), 2)
    return round(min(float(rng.lognormal(6.8, 1.6)), 50_000), 2)


def pick_txn_timestamp() -> datetime:
    """Transactions across last HISTORY_DAYS with slight recency bias."""
    days_back = min(float(rng.exponential(scale=35.0)), HISTORY_DAYS)
    seconds = random.randint(0, 86400)
    return NOW - timedelta(days=days_back, seconds=seconds)


def gen_recipient(rail: str, corridor: str) -> str:
    if rail == "MPESA_WALLET":
        if corridor == "EUR_TO_TZS":
            return f"+255{random.choice(['7', '6'])}{random.randint(1000000, 9999999)}"
        return f"+254{random.choice(['7', '1'])}{random.randint(10000000, 99999999)}"
    if rail in ("FINACLE_EFT", "FINACLE_RTGS"):
        return f"ACC_{random.randint(1, N_ACCOUNTS):07d}"
    return f"IBAN{random.randint(10**14, 10**15 - 1)}"


# ---------------------------------------------------------------------------
# 1. CUSTOMERS
# ---------------------------------------------------------------------------
print("Generating customers...")
kdpa_violation_ids = set(
    random.sample(range(1, N_CUSTOMERS + 1), N_KDPA_VIOLATION_CUSTOMERS)
)

customers = []
for i in range(1, N_CUSTOMERS + 1):
    country = random.choices(COUNTRIES, weights=COUNTRY_WEIGHTS)[0]

    if i in kdpa_violation_ids:
        # Opened 8–15 years ago, closed between opened+60d and (7y+30d) ago.
        # Window is always >= ~2 months wide.
        opened = rand_dt(
            NOW - timedelta(days=365 * 15),
            NOW - timedelta(days=365 * 8),
        )
        closed = rand_dt(
            opened + timedelta(days=60),
            NOW - timedelta(days=365 * 7 + 30),
        )
    else:
        # Opened 10 years ago to 120 days ago, so opened+60d is always
        # earlier than NOW-30d. Closed accounts then have a valid range.
        opened = rand_dt(
            NOW - timedelta(days=365 * 10),
            NOW - timedelta(days=120),
        )
        if random.random() < 0.12:
            closed = rand_dt(
                opened + timedelta(days=60),
                NOW - timedelta(days=30),
            )
        else:
            closed = None

    customers.append(
        {
            "customer_id": f"CUST_{i:07d}",
            "full_name": fake.name(),
            "national_id": gen_national_id(country),
            "phone_number": gen_phone(country),
            "kyc_tier": random.choices(KYC_TIERS, weights=KYC_WEIGHTS)[0],
            "account_opened_date": opened.date(),
            "account_closed_date": closed.date() if closed else None,
            "country_code": country,
        }
    )

customers_df = pd.DataFrame(customers)
customers_by_id = customers_df.set_index("customer_id")
all_customer_ids = list(customers_df["customer_id"])
print(f"  {len(customers_df):,} customers")

# ---------------------------------------------------------------------------
# 2. ACCOUNTS
# ---------------------------------------------------------------------------
print("Generating accounts...")
# 5,000 customers → 7,500 accounts: 2,500 get a second account.
shuffled_ids = all_customer_ids.copy()
random.shuffle(shuffled_ids)
two_account_customers = set(shuffled_ids[: N_ACCOUNTS - N_CUSTOMERS])

accounts = []
acc_idx = 0
for cid in customers_df["customer_id"]:
    n_acc = 2 if cid in two_account_customers else 1
    country = customers_by_id.loc[cid, "country_code"]
    for _ in range(n_acc):
        acc_idx += 1
        currency = gen_currency_for_country(country)
        status = random.choices(ACCOUNT_STATUSES, weights=STATUS_WEIGHTS)[0]

        inputter = random.choice(FINACLE_USERS)
        authorizer = random.choice([u for u in FINACLE_USERS if u != inputter])
        last_change = rand_dt(NOW - timedelta(days=365 * 3), NOW - timedelta(days=1))

        accounts.append(
            {
                "account_id": f"ACC_{acc_idx:07d}",
                "customer_id": cid,
                "finacle_scheme_code": random.choices(SCHEMES, weights=SCHEME_WEIGHTS)[0],
                "currency": currency,
                "balance": gen_balance(currency),
                "account_status": status,
                "last_status_change_ts": last_change,
                "inputter_id": inputter,
                "authorizer_id": authorizer,
            }
        )

accounts_df = pd.DataFrame(accounts)
assert len(accounts_df) == N_ACCOUNTS
accounts_by_id = accounts_df.set_index("account_id")
account_ids = accounts_df["account_id"].tolist()
customer_to_accounts = (
    accounts_df.groupby("customer_id")["account_id"].apply(list).to_dict()
)
print(f"  {len(accounts_df):,} accounts")

# ---------------------------------------------------------------------------
# 3. NORMAL TRANSACTIONS
# ---------------------------------------------------------------------------
print(f"Generating {N_NORMAL_TXNS:,} normal transactions...")

txn_cols = {
    "sender_account_id": [],
    "recipient_identifier": [],
    "rail_type": [],
    "corridor": [],
    "source_amount": [],
    "source_currency": [],
    "fx_rate": [],
    "txn_timestamp": [],
    "device_id": [],
}

for _ in range(N_NORMAL_TXNS):
    acc_id = random.choice(account_ids)
    corridor = random.choices(CORRIDORS, weights=CORRIDOR_WEIGHTS)[0]
    rail = random.choices(RAIL_TYPES, weights=RAIL_WEIGHTS)[0]

    txn_cols["sender_account_id"].append(acc_id)
    txn_cols["recipient_identifier"].append(gen_recipient(rail, corridor))
    txn_cols["rail_type"].append(rail)
    txn_cols["corridor"].append(corridor)
    txn_cols["source_amount"].append(gen_txn_amount(corridor))
    txn_cols["source_currency"].append(CURRENCY_BY_CORRIDOR[corridor])
    txn_cols["fx_rate"].append(FX_RATES[corridor])
    txn_cols["txn_timestamp"].append(pick_txn_timestamp())
    txn_cols["device_id"].append(f"DEV_{random.randint(100000, 999999)}")

print(f"  {len(txn_cols['sender_account_id']):,} normal transactions")

# ---------------------------------------------------------------------------
# 4. NORMAL DEVICE LOGS
# ---------------------------------------------------------------------------
print(f"Generating {N_DEVICE_LOGS - N_CROSSBORDER_INCIDENTS:,} normal device logs...")

n_normal_dev_logs = N_DEVICE_LOGS - N_CROSSBORDER_INCIDENTS
customer_devices = {
    cid: [f"DEV_{random.randint(100000, 999999)}" for _ in range(random.randint(1, 3))]
    for cid in all_customer_ids
}

normal_dev_logs = []
for _ in range(n_normal_dev_logs):
    cid = random.choice(all_customer_ids)
    device = random.choice(customer_devices[cid])
    country = customers_by_id.loc[cid, "country_code"]
    ip_country = country if random.random() < 0.90 else random.choice(COUNTRIES)

    normal_dev_logs.append(
        {
            "customer_id": cid,
            "device_id": device,
            "is_new_device": random.random() < 0.10,
            "sim_swap_flag": random.random() < 0.03,
            "ip_country": ip_country,
            "login_timestamp": rand_dt(NOW - timedelta(days=HISTORY_DAYS), NOW),
        }
    )

print(f"  {len(normal_dev_logs):,} normal device logs")

# ---------------------------------------------------------------------------
# 5. KDPA CONSENTS
# ---------------------------------------------------------------------------
print(f"Generating {N_CONSENTS:,} KDPA consent records...")

consents = []
for i in range(1, N_CUSTOMERS + 1):
    cid = f"CUST_{i:07d}"
    if i in kdpa_violation_ids:
        # Retention violation target: stale consent (>2y) with marketing still on.
        consent_ts = rand_dt(NOW - timedelta(days=365 * 5), NOW - timedelta(days=365 * 2 + 30))
        marketing = True
        cross_border = random.random() < 0.6
    else:
        consent_ts = rand_dt(NOW - timedelta(days=365 * 2), NOW)
        marketing = random.random() < 0.55
        cross_border = random.random() < 0.70

    consents.append(
        {
            "consent_id": f"CONS_{i:07d}",
            "customer_id": cid,
            "marketing_consent": marketing,
            "cross_border_sharing_consent": cross_border,
            "lawful_basis": random.choices(LAWFUL_BASES, weights=LAWFUL_WEIGHTS)[0],
            "consent_updated_ts": consent_ts,
        }
    )

consents_df = pd.DataFrame(consents)
print(f"  {len(consents_df):,} consent records")

# ---------------------------------------------------------------------------
# 6. ANOMALY INJECTION
# ---------------------------------------------------------------------------
print("Injecting anomalies...")
anomaly_txns = []
anomaly_dev_logs = []

# --- 6a. Cross-border new-device velocity spikes ---------------------------
eligible_customers = [
    c for c in all_customer_ids if len(customer_to_accounts.get(c, [])) > 0
]
crossborder_customers = random.sample(eligible_customers, N_CROSSBORDER_INCIDENTS)

for cid in crossborder_customers:
    sender_acc = random.choice(customer_to_accounts[cid])
    device = f"DEV_{random.randint(100000, 999999)}"
    country = customers_by_id.loc[cid, "country_code"]
    login_ts = rand_dt(NOW - timedelta(days=HISTORY_DAYS - 1), NOW - timedelta(minutes=30))

    anomaly_dev_logs.append(
        {
            "customer_id": cid,
            "device_id": device,
            "is_new_device": True,
            "sim_swap_flag": random.random() < 0.5,
            "ip_country": country if random.random() < 0.5 else random.choice(COUNTRIES),
            "login_timestamp": login_ts,
        }
    )

    for _ in range(CROSSBORDER_TXNS_PER_INCIDENT):
        corridor = random.choice(["USD_TO_KES", "GBP_TO_KES"])
        ts = login_ts + timedelta(minutes=random.randint(1, 19))
        anomaly_txns.append(
            {
                "sender_account_id": sender_acc,
                "recipient_identifier": f"+2547{random.randint(10000000, 99999999)}",
                "rail_type": "MPESA_WALLET",
                "corridor": corridor,
                "source_amount": round(random.uniform(1500, 15000), 2),
                "source_currency": CURRENCY_BY_CORRIDOR[corridor],
                "fx_rate": FX_RATES[corridor],
                "txn_timestamp": ts,
                "device_id": device,
            }
        )

# --- 6b. CBK structuring / smurfing ----------------------------------------
active_kes_accounts = accounts_df.loc[
    (accounts_df["account_status"] == "ACTIVE") & (accounts_df["currency"] == "KES"),
    "account_id",
].tolist()
structuring_accounts = random.sample(active_kes_accounts, N_STRUCTURING_ACCOUNTS)

for acc_id in structuring_accounts:
    t = rand_dt(NOW - timedelta(days=HISTORY_DAYS - 2), NOW - timedelta(days=1))
    for _ in range(STRUCTURING_TXNS_PER_ACCOUNT):
        t = t + timedelta(minutes=random.randint(30, 180))
        rail = random.choice(["MPESA_WALLET", "MPESA_WALLET", "FINACLE_EFT"])
        anomaly_txns.append(
            {
                "sender_account_id": acc_id,
                "recipient_identifier": gen_recipient(rail, "DOMESTIC_KES"),
                "rail_type": rail,
                "corridor": "DOMESTIC_KES",
                "source_amount": round(random.uniform(880000, 995000), 2),
                "source_currency": "KES",
                "fx_rate": 1.0,
                "txn_timestamp": t,
                "device_id": f"DEV_{random.randint(100000, 999999)}",
            }
        )

# --- 6c. Finacle maker-checker + dormant override --------------------------
dormant_accounts = accounts_df.loc[
    accounts_df["account_status"] == "DORMANT", "account_id"
].tolist()
if len(dormant_accounts) < N_MAKERCHECKER_ACCOUNTS:
    frozen = accounts_df.loc[
        accounts_df["account_status"] == "FROZEN", "account_id"
    ].tolist()
    dormant_accounts.extend(frozen[: N_MAKERCHECKER_ACCOUNTS - len(dormant_accounts)])

makerchecker_accounts = random.sample(dormant_accounts, N_MAKERCHECKER_ACCOUNTS)

for acc_id in makerchecker_accounts:
    user = random.choice(FINACLE_USERS)
    reactivation_ts = rand_dt(NOW - timedelta(days=HISTORY_DAYS - 5), NOW - timedelta(days=1))

    mask = accounts_df["account_id"] == acc_id
    accounts_df.loc[mask, "account_status"] = "ACTIVE"
    accounts_df.loc[mask, "inputter_id"] = user
    accounts_df.loc[mask, "authorizer_id"] = user
    accounts_df.loc[mask, "last_status_change_ts"] = reactivation_ts

    # High-value outbound txns shortly after reactivation.
    t = reactivation_ts
    for _ in range(MAKERCHECKER_TXNS_PER_ACCOUNT):
        t = t + timedelta(minutes=random.randint(10, 120))
        if random.random() < 0.7:
            corridor = "DOMESTIC_KES"
            amount = round(random.uniform(500000, 2500000), 2)
        else:
            corridor = random.choice(["USD_TO_KES", "GBP_TO_KES"])
            amount = round(random.uniform(5000, 25000), 2)
        rail = random.choice(["FINACLE_EFT", "FINACLE_RTGS", "MPESA_WALLET"])
        anomaly_txns.append(
            {
                "sender_account_id": acc_id,
                "recipient_identifier": gen_recipient(rail, corridor),
                "rail_type": rail,
                "corridor": corridor,
                "source_amount": amount,
                "source_currency": CURRENCY_BY_CORRIDOR[corridor],
                "fx_rate": FX_RATES[corridor],
                "txn_timestamp": t,
                "device_id": f"DEV_{random.randint(100000, 999999)}",
            }
        )

# --- 6d. KDPA retention violations: handled in customers + consents ---------
# (closed >7y ago + expired consent with marketing still on). No extra txns.

# ---------------------------------------------------------------------------
# 7. COMBINE AND FINALIZE
# ---------------------------------------------------------------------------
print("Combining and finalizing...")

all_txns = pd.DataFrame(txn_cols)
all_txns = pd.concat([all_txns, pd.DataFrame(anomaly_txns)], ignore_index=True)

assert len(all_txns) == N_TRANSACTIONS, f"Expected {N_TRANSACTIONS}, got {len(all_txns)}"

all_txns = all_txns.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
all_txns.insert(0, "txn_id", [f"TXN_{i:07d}" for i in range(1, N_TRANSACTIONS + 1)])

all_dev_logs = pd.DataFrame(normal_dev_logs + anomaly_dev_logs)
assert len(all_dev_logs) == N_DEVICE_LOGS, (
    f"Expected {N_DEVICE_LOGS}, got {len(all_dev_logs)}"
)
all_dev_logs = all_dev_logs.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
all_dev_logs.insert(0, "log_id", [f"LOG_{i:07d}" for i in range(1, N_DEVICE_LOGS + 1)])

transactions_df = all_txns[
    [
        "txn_id",
        "sender_account_id",
        "recipient_identifier",
        "rail_type",
        "corridor",
        "source_amount",
        "source_currency",
        "fx_rate",
        "txn_timestamp",
        "device_id",
    ]
]
device_logs_df = all_dev_logs[
    [
        "log_id",
        "customer_id",
        "device_id",
        "is_new_device",
        "sim_swap_flag",
        "ip_country",
        "login_timestamp",
    ]
]

# Format timestamps as ISO strings.
transactions_df["txn_timestamp"] = transactions_df["txn_timestamp"].astype(str)
device_logs_df["login_timestamp"] = device_logs_df["login_timestamp"].astype(str)
accounts_df["last_status_change_ts"] = accounts_df["last_status_change_ts"].astype(str)
consents_df["consent_updated_ts"] = consents_df["consent_updated_ts"].astype(str)

# ---------------------------------------------------------------------------
# 8. WRITE CSVs
# ---------------------------------------------------------------------------
print("Writing CSVs to data/raw/ ...")
customers_df.to_csv(RAW_DIR / "customers.csv", index=False)
accounts_df.to_csv(RAW_DIR / "accounts.csv", index=False)
transactions_df.to_csv(RAW_DIR / "transactions.csv", index=False)
device_logs_df.to_csv(RAW_DIR / "device_logs.csv", index=False)
consents_df.to_csv(RAW_DIR / "kdpa_consents.csv", index=False)

# ---------------------------------------------------------------------------
# 9. SUMMARY
# ---------------------------------------------------------------------------
anomaly_pct = 100.0 * len(anomaly_txns) / N_TRANSACTIONS
print("\n=== Summary ===")
print(f"  customers.csv     {len(customers_df):>7,} rows")
print(f"  accounts.csv      {len(accounts_df):>7,} rows")
print(f"  transactions.csv  {len(transactions_df):>7,} rows")
print(f"  device_logs.csv   {len(device_logs_df):>7,} rows")
print(f"  kdpa_consents.csv {len(consents_df):>7,} rows")
print(f"  Anomalous txns:   {len(anomaly_txns):>7,} ({anomaly_pct:.2f}%)")
print(
    f"  - Cross-border velocity:  "
    f"{N_CROSSBORDER_INCIDENTS * CROSSBORDER_TXNS_PER_INCIDENT:,} "
    f"({N_CROSSBORDER_INCIDENTS} incidents)"
)
print(
    f"  - CBK structuring:        "
    f"{N_STRUCTURING_ACCOUNTS * STRUCTURING_TXNS_PER_ACCOUNT:,} "
    f"({N_STRUCTURING_ACCOUNTS} accounts)"
)
print(
    f"  - Maker-checker override: "
    f"{N_MAKERCHECKER_ACCOUNTS * MAKERCHECKER_TXNS_PER_ACCOUNT:,} "
    f"({N_MAKERCHECKER_ACCOUNTS} accounts)"
)
print(
    f"  - KDPA violations:        {N_KDPA_VIOLATION_CUSTOMERS} customers "
    f"(closed >7y + expired consent)"
)
print(f"\nDone. SEED={SEED}")