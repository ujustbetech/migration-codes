import firebase_admin
from firebase_admin import credentials, firestore

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")  # 🔁 update path
firebase_admin.initialize_app(cred)

db = firestore.client()

COLLECTION_NAME = "usersdetail"

# ---------------- PAYMENT SKELETON ----------------

COSMO_SKELETON = {
    "amount": 0,
    "paidDate": "",
    "paymentId": "",
    "paymentMode": "",
    "screenshotFile": None,
    "screenshotPreview": "",
    "screenshotURL": "",
    "status": "unpaid"
}

ORBITER_SKELETON = {
    "adjustmentCompleted": False,
    "adjustmentRemaining": None,
    "feeType": "adjustment",
    "adjustmentLogs": []
}

# ---------------- MIGRATION LOGIC ----------------

def migrate_payment(doc_ref, data):
    updates = {}

    payment = data.get("payment")

    # Case 1️⃣ — No payment at all
    if payment is None:
        updates["payment"] = {
            "cosmo": COSMO_SKELETON,
            "orbiter": ORBITER_SKELETON
        }
        return updates

    # Case 2️⃣ — Payment exists → merge safely
    payment_updates = {}

    # ---- COSMO ----
    if "cosmo" not in payment:
        payment_updates["cosmo"] = COSMO_SKELETON
    else:
        cosmo_updates = {}
        for k, v in COSMO_SKELETON.items():
            if k not in payment["cosmo"]:
                cosmo_updates[k] = v
        if cosmo_updates:
            payment_updates["cosmo"] = {**payment["cosmo"], **cosmo_updates}

    # ---- ORBITER ----
    if "orbiter" not in payment:
        payment_updates["orbiter"] = ORBITER_SKELETON
    else:
        orbiter_updates = {}
        for k, v in ORBITER_SKELETON.items():
            if k not in payment["orbiter"]:
                orbiter_updates[k] = v
        if orbiter_updates:
            payment_updates["orbiter"] = {
                **payment["orbiter"],
                **orbiter_updates
            }

    if payment_updates:
        updates["payment"] = {
            **payment,
            **payment_updates
        }

    return updates

# ---------------- RUN MIGRATION ----------------

def run_migration(batch_size=200):
    collection_ref = db.collection(COLLECTION_NAME)
    last_doc = None
    updated = 0

    while True:
        query = collection_ref.limit(batch_size)

        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.stream())

        if not docs:
            break

        for doc in docs:
            data = doc.to_dict()
            updates = migrate_payment(doc.reference, data)

            if updates:
                doc.reference.update(updates)
                updated += 1
                print(f"✅ Updated {doc.id}")
            else:
                print(f"⏭️ Skipped {doc.id}")

        last_doc = docs[-1]

    print("\n🎉 Migration complete")
    print(f"Documents updated: {updated}")


if __name__ == "__main__":
    run_migration()
