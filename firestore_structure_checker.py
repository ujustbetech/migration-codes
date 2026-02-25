import firebase_admin
from firebase_admin import credentials, firestore
import json
from collections import defaultdict

# ---------------- CONFIG ----------------
SERVICE_ACCOUNT_PATH = "serviceAccountKey.json"  # 🔁 update if needed
COLLECTION_NAME = "Referraldev"                  # 🔁 your collection name
OUTPUT_FILE = "referral_structure_report.txt"

# ---------------- INIT FIREBASE ----------------
cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------------- HELPERS ----------------
def extract_structure(data):
    """
    Recursively extract only the structure (keys + nesting),
    ignoring actual values.
    """
    if isinstance(data, dict):
        return {k: extract_structure(v) for k, v in sorted(data.items())}
    elif isinstance(data, list):
        if not data:
            return []
        return [extract_structure(data[0])]
    else:
        return type(data).__name__


def structure_signature(structure):
    """
    Convert structure dict into a stable string signature
    """
    return json.dumps(structure, sort_keys=True)


# ---------------- MAIN LOGIC ----------------
def analyze_collection():
    docs = db.collection(COLLECTION_NAME).stream()

    structure_map = defaultdict(list)
    structure_examples = {}

    total_docs = 0

    for doc in docs:
        total_docs += 1
        data = doc.to_dict()

        structure = extract_structure(data)
        signature = structure_signature(structure)

        structure_map[signature].append(doc.id)

        if signature not in structure_examples:
            structure_examples[signature] = structure

    # ---------------- REPORT ----------------
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(f"Firestore Structure Analysis Report\n")
        f.write(f"Collection: {COLLECTION_NAME}\n")
        f.write(f"Total Documents Scanned: {total_docs}\n")
        f.write("=" * 80 + "\n\n")

        f.write(f"Total Unique Structures Found: {len(structure_map)}\n\n")

        for idx, (signature, doc_ids) in enumerate(structure_map.items(), start=1):
            f.write(f"Structure Type {idx}\n")
            f.write("-" * 40 + "\n")
            f.write(f"Document Count: {len(doc_ids)}\n")
            f.write(f"Example Document ID: {doc_ids[0]}\n\n")
            f.write("Structure (Keys & Types Only):\n")
            f.write(json.dumps(structure_examples[signature], indent=2))
            f.write("\n\n" + "=" * 80 + "\n\n")

    print("✅ Analysis complete")
    print(f"📄 Report generated: {OUTPUT_FILE}")
    print(f"🧱 Structures found: {len(structure_map)}")


# ---------------- RUN ----------------
if __name__ == "__main__":
    analyze_collection()
