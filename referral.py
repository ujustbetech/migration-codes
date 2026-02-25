import firebase_admin
from firebase_admin import credentials, firestore
import os
import time

# ---------------- ENV FIX (Windows + gRPC stability) ----------------
os.environ["GRPC_ENABLE_FORK_SUPPORT"] = "0"

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")  # 🔁 update path
firebase_admin.initialize_app(cred)
db = firestore.client()

COLLECTION = "Referraldev"  # 🔁 confirm collection name

# ---------------- BASE STRUCTURE (ADD ONLY) ----------------
BASE_STRUCTURE = {
    "adjustmentLogs": [],
    "dealLogs": [],
    "payments": [],
    "statusLogs": [],
    "cosmoOrbiter": {
        "email": None,
        "mentorName": None,
        "mentorPhone": None,
        "name": None,
        "phone": None,
        "cosmoPaid": None
    },
    "orbiter": {
        "email": None,
        "mentorName": None,
        "mentorPhone": None,
        "name": None,
        "phone": None,
        "ujbCode": None,
        "orbiterFeeAdjustment": None,
        "orbitersInfo": None,
        "paidToCosmoMentor": None,
        "paidToOrbiter": None,
        "paidToOrbiterMentor": None
    },
    "product": None,
    "service": None,
    "ujbBalance": None
}

# ---------------- MIGRATION ----------------
def run_migration(batch_size=200, dry_run=False):
    last_doc = None
    total_scanned = 0
    updated = 0
    skipped = 0
    batch_no = 1

    print("\n🚀 Starting Referral Schema Migration")
    print("Mode:", "DRY RUN" if dry_run else "WRITE")
    print("=" * 50)

    while True:
        query = db.collection(COLLECTION).limit(batch_size)
        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.stream())
        if not docs:
            break

        print(f"\n📦 Processing batch {batch_no} ({len(docs)} docs)")
        batch_no += 1

        for doc in docs:
            total_scanned += 1
            data = doc.to_dict()
            updates = {}

            for field, default_value in BASE_STRUCTURE.items():
                if field not in data:
                    updates[field] = default_value

            if updates:
                if dry_run:
                    print(f"[DRY RUN] {doc.id} → adding {list(updates.keys())}")
                else:
                    doc.reference.update(updates)
                    updated += 1
            else:
                skipped += 1

            if total_scanned % 100 == 0:
                print(f"🔍 Scanned {total_scanned} documents...")

        last_doc = docs[-1]
        time.sleep(0.2)  # gentle throttle to avoid gRPC timeouts

    print("\n🎉 REFERRAL SCHEMA MIGRATION COMPLETE")
    print("=" * 50)
    print(f"Total documents scanned : {total_scanned}")
    print(f"Documents updated       : {updated}")
    print(f"Documents skipped       : {skipped}")
    print("✅ No existing data was modified.")

# ---------------- RUN ----------------
if __name__ == "__main__":
    # 🔁 RECOMMENDED:
    # 1) First run with dry_run=True
    # 2) Verify output
    # 3) Run with dry_run=False

    run_migration(dry_run=False)
