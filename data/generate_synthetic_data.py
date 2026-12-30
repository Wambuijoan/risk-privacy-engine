from pathlib import Path

import pandas as pd
from faker import Faker

try:
    fake = Faker("en_KE")
except AttributeError:
    fake = Faker("en_US")

out = Path("data/raw/transactions.csv")
out.parent.mkdir(parents=True, exist_ok=True)

corridors = ["USD_TO_KES", "GBP_TO_KES", "EUR_TO_TZS"]

rows = []
for i in range(250):
    rows.append(
        {
            "transaction_id": f"TXN-{i + 1:06d}",
            "full_name": fake.name(),
            "email": fake.email(),
            "phone": fake.phone_number(),
            "national_id": fake.numerify("########"),
            "account_number": fake.bban(),
            "amount": round(
                fake.pyfloat(left_digits=6, right_digits=2, positive=True), 2
            ),
            "corridor": fake.random_element(corridors),
            "transaction_date": fake.date_time_between(
                start_date="-90d", end_date="now"
            ).isoformat(),
        }
    )

pd.DataFrame(rows).to_csv(out, index=False)
print(f"Wrote {len(rows)} synthetic rows to {out}")