import firebase_admin
from firebase_admin import credentials, firestore
import json
from collections import defaultdict

# ---------- SAFETY LOCK ----------
WRITE_MODE = False
assert WRITE_MODE is False, "❌ Write mode accidentally enabled — stopping script!"

print("\n🔍 SAFE MODE ENABLED — Read-only analysis.")
print("🛡️ No data will be created, updated, or deleted.\n")


# ---------- FIRESTORE SETUP ----------
cred = credentials.Certificate(r"d:\Users\Dell\Desktop\Firebasemigration\serviceAccountKey.json")  # change if needed
firebase_admin.initialize_app(cred)
db = firestore.client()


# ---------- STRUCTURE NORMALIZER ----------
def normalize(value):
    """Convert data into generalized structure types."""
    if isinstance(value, dict):
        return {k: normalize(v) for k, v in value.items()}
    elif isinstance(value, list):
        if len(value) == 0:
            return ["EMPTY_LIST"]
        return [normalize(value[0])]  # infer structure from first item
    else:
        # readable type names
        typename = type(value).__name__
        return (
            "string" if typename == "str" else
            "number" if typename in ("int", "float") else
            "null" if value is None else typename
        )


def freeze_structure(structure):
    """Convert dict/list structure into a unique hashable signature."""
    if isinstance(structure, dict):
        return tuple(sorted((k, freeze_structure(v)) for k, v in structure.items()))
    elif isinstance(structure, list):
        return tuple(freeze_structure(v) for v in structure)
    return structure


# ---------- SCAN COLLECTION ----------
structure_catalog = defaultdict(lambda: {"count": 0, "example": None})

def scan_firestore(collection_name="Referraldev"):

    docs = db.collection(collection_name).stream()

    for doc in docs:
        data = doc.to_dict()
        normalized = normalize(data)
        signature = freeze_structure(normalized)

        structure_catalog[signature]["count"] += 1

        if structure_catalog[signature]["example"] is None:
            structure_catalog[signature]["example"] = {
                "document_id": doc.id,
                "structure": normalized
            }

    # ---------- OUTPUT TO TXT ----------
    with open("structure_report.txt", "w", encoding="utf-8") as f:

        f.write("🔥 FIRESTORE DATA STRUCTURE REPORT (READ-ONLY) 🔥\n")
        f.write("================================================\n")
        f.write("🛡️ SAFE MODE — No Firestore data was modified.\n\n")

        for i, (signature, details) in enumerate(structure_catalog.items(), start=1):
            f.write("--------------------------------------------\n")
            f.write(f"TYPE {i} STRUCTURE (found in {details['count']} documents)\n")
            f.write("--------------------------------------------\n\n")

            json_str = json.dumps(details["example"]["structure"], indent=4)
            f.write(json_str)
            f.write("\n\nExample Document ID: " + details["example"]["document_id"])
            f.write("\n\n\n")

    print("📄 structure_report.txt has been generated safely.\n")


scan_firestore("Referraldev")
