import pandas as pd
import firebase_admin
from firebase_admin import credentials, firestore

# -------------------------------- FIREBASE INIT --------------------------------

cred = credentials.Certificate(r"d:\Users\Dell\Desktop\Firebasemigration\serviceAccountKey.json")
firebase_admin.initialize_app(cred)

db = firestore.client()

# -------------------------------------------------------------------------------

SERVICE_COLUMNS = [
    "Service 1",
    "Service 2",
    "Service 3",
    "Service 4",
    "Service 5"
]

PRODUCT_COLUMNS = [
    "Product 1",
    "Product 2",
    "Product 3",
    "Product 4",
    "Product 5"
]

# -------------------------------------------------------------------------------

def parse_cell(text):
    """Extract Name, Description & Keywords from formatted cell."""
    if not isinstance(text, str) or text.strip() == "" or text.strip() == "—":
        return None

    import re
    name_match = re.search(r"Name:\s*([^,]+)", text, re.IGNORECASE)
    description_match = re.search(r"Description:\s*([^,]+)", text, re.IGNORECASE)
    keywords_match = re.search(r"Keywords:\s*([^,]+)", text, re.IGNORECASE)

    return {
        "name": name_match.group(1).strip() if name_match else "",
        "description": description_match.group(1).strip() if description_match else "",
        "keywords": keywords_match.group(1).strip() if keywords_match else "",
    }

# -------------------------------------------------------------------------------

def normalize_structure(data):
    """Ensure services/products are dictionaries. Convert list -> dict if needed."""
    if isinstance(data, list):
        return {str(i): item for i, item in enumerate(data)}
    elif isinstance(data, dict):
        return data
    return {}

# -------------------------------------------------------------------------------

def update_users():
    print("📄 Reading Excel file...")

    df = pd.read_excel("Copy of AllUsersExport (1)(1).xlsx")

    print(f"📌 Total rows found: {len(df)}\n")

    for index, row in df.iterrows():

        ujb_code = row.get("UJBCode")

        if not ujb_code:
            continue

        user_ref = db.collection("usersdetail").document(str(ujb_code))
        user_doc = user_ref.get()

        if not user_doc.exists:
            print(f"❌ Skipped (User Not Found): {ujb_code}")
            continue

        user_data = user_doc.to_dict()

        # Normalize Firestore structure
        updated_services = normalize_structure(user_data.get("services", {}))
        updated_products = normalize_structure(user_data.get("products", {}))

        # ------------------------------ UPDATE SERVICES --------------------------------
        for i, col in enumerate(SERVICE_COLUMNS):
            parsed = parse_cell(row.get(col))
            if parsed:
                updated_services[str(i)] = {
                    **updated_services.get(str(i), {}),
                    "serviceName": parsed["name"],
                    "description": parsed["description"],
                    "keywords": parsed["keywords"],
                }

        # ------------------------------ UPDATE PRODUCTS --------------------------------
        for i, col in enumerate(PRODUCT_COLUMNS):
            parsed = parse_cell(row.get(col))
            if parsed:
                updated_products[str(i)] = {
                    **updated_products.get(str(i), {}),
                    "productName": parsed["name"],
                    "description": parsed["description"],
                    "keywords": parsed["keywords"],
                }

        # -------------------------------- WRITE TO FIRESTORE --------------------------------
        update_data = {
            "services": updated_services,
            "products": updated_products
        }

        user_ref.update(update_data)
        print(f"✅ Updated: {ujb_code}")

    print("\n🎉 DONE! All applicable users updated successfully.")

# -------------------------------------------------------------------------------

if __name__ == "__main__":
    update_users()
