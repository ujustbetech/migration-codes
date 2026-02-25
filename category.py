import firebase_admin
from firebase_admin import credentials, firestore
import pandas as pd

# ---------- FIREBASE INIT ----------
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------- CONFIG ----------
TARGET_COLLECTION = "usersdetail"
EXCEL_PATH = "ReferralTracking_Python_Mapped_v4.xlsx"

# ---------- LOAD EXCEL & BUILD MAP ----------
def load_category_map():
    df = pd.read_excel(EXCEL_PATH)

    category_map = {}

    for _, row in df.iterrows():
        category = row.get("Referral Category")

        if pd.isna(category):
            continue

        category = category.strip()

        # Use BOTH columns
        cosmo_code = row.get("CosmOrbiter UJB Code")
        orbiter_code = row.get("Orbiter_ujbCode")

        if pd.notna(cosmo_code):
            category_map[str(cosmo_code).strip()] = category

        if pd.notna(orbiter_code):
            category_map[str(orbiter_code).strip()] = category

    print(f"📄 Loaded {len(category_map)} keyCategory mappings (Cosmo + Orbiter)")
    return category_map


# ---------- MAIN LOGIC (SAFE APPEND ONLY) ----------
def safe_keycategory_append():
    target_ref = db.collection(TARGET_COLLECTION)
    category_map = load_category_map()

    total_updated = 0
    total_skipped = 0

    for ujb_code, key_category in category_map.items():
        doc_ref = target_ref.document(ujb_code)
        snap = doc_ref.get()

        if not snap.exists:
            total_skipped += 1
            continue

        # 🔒 SAFE WRITE (ADD ONLY)
        doc_ref.set(
            {
                "keyCategory": key_category
            },
            merge=True   # 🔒 NO DATA LOSS
        )

        total_updated += 1
        print(f"✅ keyCategory added → {ujb_code} | {key_category}")

    print("\n🎉 keyCategory migration completed safely")
    print(f"✔ Updated : {total_updated}")
    print(f"⏭ Skipped : {total_skipped} (doc not found)")


# ---------- RUN ----------
if __name__ == "__main__":
    safe_keycategory_append()
