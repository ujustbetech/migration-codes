import firebase_admin
from firebase_admin import credentials, firestore

# ================= CONFIG =================
SERVICE_ACCOUNT_PATH = "serviceAccountKey.json"
COLLECTION_NAME = "Referraldev"
DOCUMENT_ID = "YOUR_DOCUMENT_ID"
DRY_RUN = True  # Set False when ready

# ================= INIT =================
cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client()

print("🔥 Connected to Firestore")


# ================= TRANSFORM =================
def build_product_from_service(data):
    service = data.get("service", {})
    single = service.get("single", {})
    multiple = service.get("multiple", {})
    agreed_value = service.get("agreedValue", {})

    product = {
        "name": single.get("name", "Migrated Service"),
        "description": single.get("description", ""),
        "imageURL": single.get("imageURL", ""),
        "keywords": single.get("keywords", ""),
        "referralId": data.get("referralId", ""),
        "referralSource": data.get("referralSource", ""),
        "referralType": data.get("referralType", ""),
        "service": None,  # compatibility placeholder
        "agreedValue": {
            "mode": agreed_value.get("mode", "single"),
            "single": {
                "type": single.get("type", ""),
                "value": single.get("percentage") or single.get("value") or ""
            },
            "multiple": {
                "slabs": multiple.get("slabs", [])
            }
        }
    }
    return product


# ================= MIGRATE ONE =================
def migrate_one():
    doc_ref = db.collection(COLLECTION_NAME).document(DOCUMENT_ID)
    doc = doc_ref.get()

    if not doc.exists:
        print("❌ Document not found")
        return

    data = doc.to_dict()
    print(f"\n📄 Found document: {DOCUMENT_ID}")

    # Already has product?
    if data.get("product"):
        print("⚠ Product already exists — skipping")
        return

    if not data.get("service"):
        print("⚠ No service field found")
        return

    product = build_product_from_service(data)

    update_payload = {
        "product": product,
        "schemaVersion": 2,
        "schemaMigratedAt": firestore.SERVER_TIMESTAMP
    }

    print("\n🔄 Migration Preview:")
    print("Will ADD: product")
    print("Will KEEP: service")
    print("Will KEEP: all financial data")

    if DRY_RUN:
        print("\n🧪 DRY RUN — No changes written")
        return

    doc_ref.update(update_payload)
    print("\n✅ Migration complete (non-destructive)")


# ================= RUN =================
if __name__ == "__main__":
    migrate_one()