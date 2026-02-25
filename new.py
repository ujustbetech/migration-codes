import firebase_admin
from firebase_admin import credentials, firestore
import os

# ---------------- ENV FIX (Windows + Python 3.13) ----------------
os.environ["GRPC_ENABLE_FORK_SUPPORT"] = "0"

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")  # 🔁 update path
firebase_admin.initialize_app(cred)
db = firestore.client()

COLLECTION = "usersdetail"

# ---------------- MIGRATION ----------------
def run_migration(batch_size=200):
    last_doc = None
    updated = 0
    skipped = 0

    while True:
        query = db.collection(COLLECTION).limit(batch_size)
        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.stream())
        if not docs:
            break

        for doc in docs:
            data = doc.to_dict()

            payment = data.get("payment", {})
            orbiter = payment.get("orbiter")

            # Skip users without orbiter block
            if not isinstance(orbiter, dict):
                skipped += 1
                continue

            current_amount = orbiter.get("amount")

            # Only update if not already 1000
            if current_amount != 1000:
                doc.reference.update({
                    "payment.orbiter.amount": 1000
                })
                updated += 1
                print(f"✅ Updated {doc.id} | amount: {current_amount} → 1000")
            else:
                skipped += 1

        last_doc = docs[-1]

    print("\n🎉 MIGRATION COMPLETE")
    print(f"Documents updated: {updated}")
    print(f"Documents skipped: {skipped}")

if __name__ == "__main__":
    run_migration()
