import firebase_admin
from firebase_admin import credentials, firestore
import json

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

COLLECTION = "ReferralDev"

# ---------------- BASE (GOLDEN) STRUCTURE ----------------
BASE_STRUCTURE = {
    "adjustmentLogs": [],
    "cosmoOrbiter": {
        "email": None,
        "mentorName": None,
        "mentorPhone": None,
        "name": None,
        "phone": None,
        "cosmoPaid": None
    },
    "dealLogs": [],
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
    "payments": [],
    "product": {
        "agreedValue": {"mode": None},
        "single": {"type": None, "value": None},
        "description": None,
        "imageURL": None,
        "keywords": None,
        "name": None
    },
    "referralId": None,
    "referralSource": None,
    "referralType": None,
    "service": None,
    "statusLogs": [],
    "ujbBalance": None
}

# ---------------- OLD → NEW FIELD MAPPINGS ----------------
FIELD_MAPPINGS = {
    "cosmo_name": "cosmoOrbiter.name",
    "cosmo_email": "cosmoOrbiter.email",
    "cosmo_phone": "cosmoOrbiter.phone",
    "cosmo_paid": "cosmoOrbiter.cosmoPaid",
    "cosmo_mentor_name": "cosmoOrbiter.mentorName",
    "cosmo_mentor_phone": "cosmoOrbiter.mentorPhone",

    "orbiter_name": "orbiter.name",
    "orbiter_email": "orbiter.email",
    "orbiter_phone": "orbiter.phone",
    "orbiter_code": "orbiter.ujbCode",
    "orbiter_fee_adj": "orbiter.orbiterFeeAdjustment",

    "refId": "referralId",
    "ref_source": "referralSource",
    "ref_type": "referralType",

    "balance": "ujbBalance"
}

# ---------------- HELPERS ----------------
def get_nested(data, path):
    cur = data
    for key in path.split("."):
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur

def find_missing(base, current, path=""):
    missing = []
    for key, value in base.items():
        full_path = f"{path}.{key}" if path else key
        if key not in current:
            missing.append(full_path)
        elif isinstance(value, dict) and isinstance(current.get(key), dict):
            missing.extend(find_missing(value, current[key], full_path))
    return missing

# ---------------- DRY RUN ----------------
docs = db.collection(COLLECTION).stream()

report_lines = []
affected_docs = 0

for doc in docs:
    data = doc.to_dict()
    doc_changes = []

    # Check field mappings
    for old_field, new_field in FIELD_MAPPINGS.items():
        old_val = get_nested(data, old_field)
        new_val = get_nested(data, new_field)

        if old_val is not None and new_val is None:
            doc_changes.append(
                f"  MAP: {old_field}  →  {new_field}  (value preserved)"
            )

    # Check missing structure fields
    missing_fields = find_missing(BASE_STRUCTURE, data)
    for field in missing_fields:
        doc_changes.append(f"  ADD: missing field → {field}")

    if doc_changes:
        affected_docs += 1
        report_lines.append(f"\nDOCUMENT: {doc.id}")
        report_lines.extend(doc_changes)

# ---------------- WRITE REPORT ----------------
with open("dry_run_referral_migration_report.txt", "w", encoding="utf-8") as f:
    f.write("DRY RUN REPORT — NO DATA WAS MODIFIED\n")
    f.write("=" * 50 + "\n")
    f.write(f"Affected documents: {affected_docs}\n")
    f.write("=" * 50 + "\n")
    f.write("\n".join(report_lines))

print("✅ DRY RUN COMPLETE")
print("📄 Output file: dry_run_referral_migration_report.txt")
