import firebase_admin
from firebase_admin import credentials, firestore
from docx import Document
import json
from collections import defaultdict

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")  # update path
firebase_admin.initialize_app(cred)

db = firestore.client()

COLLECTION_NAME = "usersdetail"
OUTPUT_FILE = "usersdetail_schema_report.docx"

# ---------------- HELPERS ----------------

def normalize_structure(data):
    """
    Convert document into a structure signature:
    - keys only
    - nested keys reduced to shape
    """
    if isinstance(data, dict):
        return {k: normalize_structure(v) for k, v in sorted(data.items())}
    elif isinstance(data, list):
        if not data:
            return []
        return [normalize_structure(data[0])]
    else:
        return type(data).__name__


def extract_special_sections(doc):
    sections = {}
    for key in ["payment", "businessKYC", "personalKYC", "services", "products", "subscription"]:
        if key in doc:
            sections[key] = True
    return sections


# ---------------- MAIN ANALYSIS ----------------

docs = db.collection(COLLECTION_NAME).stream()

structure_map = {}
structure_docs = defaultdict(list)

for doc in docs:
    data = doc.to_dict()
    structure_signature = json.dumps(normalize_structure(data), sort_keys=True)

    if structure_signature not in structure_map:
        structure_map[structure_signature] = {
            "example": data,
            "doc_id": doc.id,
            "special_sections": extract_special_sections(data)
        }

    structure_docs[structure_signature].append(doc.id)

# ---------------- WORD REPORT ----------------

document = Document()
document.add_heading("Firestore usersdetail Schema Anakysis ", level=1)

document.add_paragraph(
    f"Total distinct schema formats found: {len(structure_map)}\n"
    f"Collection analyzed: {COLLECTION_NAME}\n"
)

for idx, (signature, info) in enumerate(structure_map.items(), start=1):
    document.add_heading(f"Schema Type {idx}", level=2)

    document.add_paragraph(f"Example Document ID: {info['doc_id']}")
    document.add_paragraph(f"Documents with this structure: {len(structure_docs[signature])}")

    if info["special_sections"]:
        document.add_paragraph(
            "Special sections present: " +
            ", ".join(info["special_sections"].keys())
        )

    document.add_paragraph("Top-level fields:")
    for key in sorted(info["example"].keys()):
        document.add_paragraph(f"• {key}", style="List Bullet")

    document.add_paragraph("Full Example JSON:")
    document.add_paragraph(
        json.dumps(info["example"], indent=2),
        style="Intense Quote"
    )

    document.add_page_break()

document.save(OUTPUT_FILE)

print(f"\n✅ Schema analysis complete")
print(f"📄 Report generated: {OUTPUT_FILE}")
print(f"📊 Total schema types: {len(structure_map)}")
