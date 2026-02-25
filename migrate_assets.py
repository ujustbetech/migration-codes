import os
import requests
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, storage, firestore

# --------------------- FIREBASE INIT ---------------------

cred = credentials.Certificate(r"d:\Users\Dell\Desktop\Firebasemigration\serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    'storageBucket': 'monthlymeetingapp.appspot.com'
})

bucket = storage.bucket()
db = firestore.client()

# --------------------- CONFIG ---------------------

BASE_URL = "https://firebasestorage.googleapis.com/v0/b/monthlymeetingapp.appspot.com/o/"
TEMP_FOLDER = "temp_assets"

os.makedirs(TEMP_FOLDER, exist_ok=True)

# --------------------- UTILS ---------------------

def safe_download(url, local_path):
    try:
        r = requests.get(url, timeout=30)
        if r.status_code == 200:
            with open(local_path, 'wb') as f:
                f.write(r.content)
            return True
        return False
    except Exception as e:
        print(f"❌ Download error: {e}")
        return False


def upload_to_new_path(local_path, new_storage_path):
    blob = bucket.blob(new_storage_path)
    blob.upload_from_filename(local_path)
    print(f"✅ Uploaded → {new_storage_path}")


def build_new_folder(ujb_code, mobile):
    now = datetime.now()
    year = now.strftime("%Y")
    month = now.strftime("%m")
    return f"UserAsset/{year}/{month}/{ujb_code}_{mobile}"


# --------------------- MAIN MIGRATION ---------------------

def migrate_user_assets():
    users_ref = db.collection("usersdetail")
    users = users_ref.stream()

    print("🚀 Starting Migration...")

    for user in users:
        data = user.to_dict()
        ujb = data.get("UJBCode")
        mobile = data.get("MobileNo")

        if not ujb or not mobile:
            continue

        print(f"\n👤 Processing: {ujb}")

        new_base_path = build_new_folder(ujb, mobile)

        # Handle SERVICES
        services = data.get("services", [])
        for i, service in enumerate(services):
            url = service.get("imageURL")
            if not url:
                continue

            file_name = f"service_{i}.jpg"
            local_file = os.path.join(TEMP_FOLDER, file_name)

            print(f"⬇ Downloading service {i}")

            if safe_download(url, local_file):
                upload_to_new_path(local_file, f"{new_base_path}/{file_name}")

        # Handle PRODUCTS
        products = data.get("products", [])
        for i, product in enumerate(products):
            url = product.get("imageURL")
            if not url:
                continue

            file_name = f"product_{i}.jpg"
            local_file = os.path.join(TEMP_FOLDER, file_name)

            print(f"⬇ Downloading product {i}")

            if safe_download(url, local_file):
                upload_to_new_path(local_file, f"{new_base_path}/{file_name}")

    print("\n🎉 MIGRATION COMPLETE")


# --------------------- RUN ---------------------

if __name__ == "__main__":
    migrate_user_assets()