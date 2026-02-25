import firebase_admin
from firebase_admin import credentials, firestore
import json
from collections import defaultdict

# ---------- FIREBASE INIT ----------
cred = credentials.Certificate("serviceAccountKey.json")  # update path
firebase_admin.initialize_app(cred)

db = firestore.client()
COLLECTION_NAME = "Referraldev"   # 🔁 confirm collection name

# ---------- HELPERS ----------
def get_schema_signature(data):
    """
    Recursively generate a schema signature (keys only).
    """
    if isinstance(data, dict):
        return {
            k: get_schema_signature(v)
            for k, v in sorted(data.items())
        }
    elif isinstance(data, list):
        if not data:
            return []
        return [get_schema_signature(data[0])]
    else:
        return type(data).__name__

# ---------- SCAN ----------
schema_groups = defaultdict(list)
total_docs = 0

for doc in db.collection(COLLECTION_NAME).stream():
    total_docs += 1
    data = doc.to_dict()
    signature = json.dumps(get_schema_signature(data), sort_keys=True)
    schema_groups[signature].append(doc.id)

# ---------- REPORT ----------
print("\n📊 REFERRAL SCHEMA ANALYSIS")
print("=" * 50)
print(f"Total referral documents: {total_docs}")
print(f"Unique schema types: {len(schema_groups)}\n")

for idx, (schema, doc_ids) in enumerate(schema_groups.items(), start=1):
    print(f"🔹 Schema Type {idx}")
    print(f"   Documents count: {len(doc_ids)}")
    print(f"   Sample Doc ID: {doc_ids[0]}")
    print("-" * 40)

print("\n✅ Scan complete — NO data modified.")
