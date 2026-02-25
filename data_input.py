import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd
import os

# ---------------- ENV FIX (Windows + Python 3.13) ----------------
os.environ["GRPC_ENABLE_FORK_SUPPORT"] = "0"

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")  # update path
firebase_admin.initialize_app(cred)
db = firestore.client()

COLLECTION = "usersdetail"
EXCEL_PATH = "Orbiter Registration Fees Data.xlsx"

# ---------------- LOAD EXCEL ----------------
df = pd.read_excel(EXCEL_PATH)

# Normalize column names (safe)
df.columns = [c.strip() for c in df.columns]

# Build lookup: UJBCode -> Balance Amount
balance_map = {
    str(row["UJB Code"]).strip(): row["Balance Amount"]
    for _, row in df.iterrows()
    if pd.notna(row["UJB Code"])
}

# ---------------- MIGRATION ----------------
def run_migration(batch_size=200):
    last_doc = None
    updated = 0
    skipped = 0
    excel_missing = 0

    while True:
        query = db.collection(COLLECTION).limit(batch_size)
        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.stream())
        if not docs:
            break

        for doc in docs:
            data = doc.to_dict()
            ujb = data.get("UJBCode")

            if not ujb or ujb not in balance_map:
                excel_missing += 1
                continue

            payment = data.get("payment", {})
            orbiter = payment.get("orbiter", {})

            updates = {}

            # ---- amount ----
            if orbiter.get("amount") is None:
                updates["payment.orbiter.amount"] = 1000

            # ---- adjustmentRemaining ----
            if orbiter.get("adjustmentRemaining") is None:
                updates["payment.orbiter.adjustmentRemaining"] = balance_map[ujb]

            # ---- adjustmentLogs ----
            if "adjustmentLogs" not in orbiter:
                updates["payment.orbiter.adjustmentLogs"] = []

            if updates:
                doc.reference.update(updates)
                updated += 1
                print(f"✅ Updated {doc.id}")
            else:
                skipped += 1

        last_doc = docs[-1]

    print("\n🎉 ENRICHMENT COMPLETE")
    print(f"Updated documents: {updated}")
    print(f"Skipped documents: {skipped}")
    print(f"UJB not found in Excel: {excel_missing}")

if __name__ == "__main__":
    run_migration()
