from firebase_admin import firestore, credentials, initialize_app

cred = credentials.Certificate("serviceAccountKey.json")
initialize_app(cred)
db = firestore.client()

COLLECTION_NAME = "usersdetail"

missing = 0
total = 0

for doc in db.collection(COLLECTION_NAME).stream():
    total += 1
    d = doc.to_dict()

    payment = d.get("payment", {})
    cosmo = payment.get("cosmo")
    orbiter = payment.get("orbiter")

    if (
        not payment
        or cosmo is None
        or orbiter is None
        or "adjustmentLogs" not in orbiter
    ):
        missing += 1
        print(f"❌ Missing payment structure in {doc.id}")

print("\n===== VERIFICATION RESULT =====")
print(f"Total documents: {total}")
print(f"Incomplete documents: {missing}")
