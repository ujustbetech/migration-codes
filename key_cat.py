import firebase_admin
from firebase_admin import credentials, firestore

# =====================================================
# FIREBASE INITIALIZATION
# =====================================================
SERVICE_ACCOUNT_PATH = "serviceAccountKey.json"  # update path if needed

cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
firebase_admin.initialize_app(cred)

db = firestore.client()

# =====================================================
# CONFIG
# =====================================================
COLLECTION_NAME = "usersdetail"
TARGET_CATEGORY = "Orbiter"
FIELD_TO_DELETE = "keyCategory"
BATCH_LIMIT = 450  # Firestore safe batch size

# =====================================================
# PROCESS
# =====================================================
docs = (
    db.collection(COLLECTION_NAME)
    .where("Category", "==", TARGET_CATEGORY)
    .stream()
)

batch = db.batch()
batch_count = 0
updated_docs = 0

print("🚀 Starting cleanup...\n")

for doc in docs:
    doc_ref = doc.reference
    data = doc.to_dict()

    # Safety check (optional but good)
    if FIELD_TO_DELETE in data:
        batch.update(doc_ref, {
            FIELD_TO_DELETE: firestore.DELETE_FIELD
        })
        batch_count += 1
        updated_docs += 1

        print(f"✔ Removing '{FIELD_TO_DELETE}' from document: {doc.id}")

        # Commit batch if limit reached
        if batch_count == BATCH_LIMIT:
            batch.commit()
            print("📦 Batch committed\n")
            batch = db.batch()
            batch_count = 0

# Commit remaining updates
if batch_count > 0:
    batch.commit()
    print("📦 Final batch committed\n")

print("✅ DONE")
print(f"🧹 Total documents updated: {updated_docs}")
