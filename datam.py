"""
FINAL SAFE CLEANUP (CRASH-PROOF)
--------------------------------
✔ Deletes ONLY payments subcollection docs
✔ NEVER touches main documents
✔ Uses pagination (no stream timeouts)
✔ Safe to re-run multiple times
"""

from firebase_admin import credentials, firestore, initialize_app

# ================= CONFIG =================
SERVICE_ACCOUNT_PATH = "./serviceAccountKey.json"
COLLECTION_NAME = "Referraldev"
PAGE_SIZE = 50        # pagination for parent docs
BATCH_SIZE = 300      # Firestore safe delete batch
# =========================================

#  Init Firebase
cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
initialize_app(cred)
db = firestore.client()


def delete_payments_subcollection_safe():
    print("🔍 Starting SAFE payments subcollection cleanup...")

    last_doc = None
    total_deleted = 0
    affected_docs = 0

    while True:
        query = db.collection(COLLECTION_NAME).limit(PAGE_SIZE)

        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.get())
        if not docs:
            break

        for ref_doc in docs:
            payments_ref = ref_doc.reference.collection("payments")

            while True:
                payment_docs = list(payments_ref.limit(BATCH_SIZE).get())
                if not payment_docs:
                    break

                batch = db.batch()
                for pay_doc in payment_docs:
                    batch.delete(pay_doc.reference)
                    total_deleted += 1

                batch.commit()
                affected_docs += 1

                print(
                    f"🧹 Deleted {len(payment_docs)} payment docs "
                    f"for referral doc: {ref_doc.id}"
                )

        last_doc = docs[-1]

    print("✅ CLEANUP COMPLETE")
    print(f"📄 Referral docs affected: {affected_docs}")
    print(f"🗑️ Payment docs deleted: {total_deleted}")


if __name__ == "__main__":
    delete_payments_subcollection_safe()
