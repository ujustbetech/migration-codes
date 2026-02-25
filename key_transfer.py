import firebase_admin
from firebase_admin import credentials, firestore

# ---------- FIREBASE INIT ----------
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------- CONFIG ----------
SOURCE_COLLECTION = "userdetail"
TARGET_COLLECTION = "usersdetail"
BATCH_SIZE = 50   # safe batch size to avoid timeout


# ---------- KEYWORD MERGE (APPEND, NO DELETE) ----------
def merge_keywords(existing, incoming):
    if not incoming:
        return existing

    if not existing:
        return incoming

    existing_set = set(k.strip().lower() for k in existing.split(",") if k.strip())
    incoming_set = set(k.strip().lower() for k in incoming.split(",") if k.strip())

    merged = existing_set.union(incoming_set)

    return ", ".join(sorted(merged))


# ---------- MAIN LOGIC ----------
def safe_keyword_append():
    source_ref = db.collection(SOURCE_COLLECTION)
    target_ref = db.collection(TARGET_COLLECTION)

    last_doc = None
    total_updated = 0

    while True:
        query = source_ref.order_by("__name__").limit(BATCH_SIZE)

        if last_doc:
            query = query.start_after(last_doc)

        docs = list(query.stream())

        if not docs:
            break

        for doc in docs:
            last_doc = doc
            source_data = doc.to_dict()

            # SOURCE FIELD NAME (with space)
            ujb_code = source_data.get("UJB Code")
            if not ujb_code:
                continue

            target_doc_ref = target_ref.document(ujb_code)
            target_snap = target_doc_ref.get()

            if not target_snap.exists:
                continue

            target_data = target_snap.to_dict()

            source_services = source_data.get("services", [])
            source_products = source_data.get("products", [])

            target_services = target_data.get("services", [])
            target_products = target_data.get("products", [])

            # ---------- MERGE SERVICES ----------
            updated_services = []
            for t in target_services:
                t_copy = dict(t)

                match = next(
                    (s for s in source_services
                     if s.get("name") == t.get("name") and s.get("keywords")),
                    None
                )

                if match:
                    t_copy["keywords"] = merge_keywords(
                        t.get("keywords", ""),
                        match.get("keywords", "")
                    )

                updated_services.append(t_copy)

            # ---------- MERGE PRODUCTS ----------
            updated_products = []
            for t in target_products:
                t_copy = dict(t)

                match = next(
                    (p for p in source_products
                     if p.get("name") == t.get("name") and p.get("keywords")),
                    None
                )

                if match:
                    t_copy["keywords"] = merge_keywords(
                        t.get("keywords", ""),
                        match.get("keywords", "")
                    )

                updated_products.append(t_copy)

            # ---------- SAFE WRITE ----------
            target_doc_ref.set(
                {
                    "services": updated_services,
                    "products": updated_products
                },
                merge=True   # 🔒 NO DATA LOSS
            )

            total_updated += 1
            print(f"✅ Updated keywords safely → {ujb_code}")

        print(f"📦 Batch completed | Total processed: {total_updated}")

    print("🎉 Keyword append completed safely (NO deletions, NO overwrites)")


# ---------- RUN ----------
if __name__ == "__main__":
    safe_keyword_append()
