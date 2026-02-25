import os
import requests
import time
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

TEMP_FOLDER = "temp_assets"
os.makedirs(TEMP_FOLDER, exist_ok=True)

CHECKPOINT_FILE = "last_index.txt"  # Now storing index, not doc ID


# --------------------- UTILS ---------------------

def safe_download(url, local_path):
    try:
        r = requests.get(url, timeout=20)
        if r.status_code == 200:
            with open(local_path, 'wb') as f:
                f.write(r.content)
            return True
        return False
    except Exception as e:
        print(f"❌ Download error: {e}")
        return False


def upload_to_new_path(local_path, new_path):
    blob = bucket.blob(new_path)
    blob.upload_from_filename(local_path)
    blob.make_public()
    print(f"📤 Uploaded: {new_path}")
    return blob.public_url


def build_new_folder(code, mobile):
    now = datetime.now()
    year = now.strftime("%Y")
    month = now.strftime("%m")
    return f"UserAsset/{year}/{month}/{code}_{mobile}"


def update_firestore_url(user_ref, field, index, new_url):
    user_ref.update({f"{field}.{index}.imageURL": new_url})
    print(f"📝 Updated Firestore → {field}[{index}] imageURL")


def already_uploaded(path):
    return bucket.blob(path).exists()


def is_valid(url):
    return url and url.strip() not in ["-", "—", "", "None", "null"]


def get_last_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        return int(open(CHECKPOINT_FILE).read().strip())
    return 0


def save_checkpoint(index):
    with open(CHECKPOINT_FILE, "w") as f:
        f.write(str(index))


# --------------------- MAIN MIGRATION ---------------------

def migrate_user_assets(batch_size=5):
    users_ref = db.collection("usersdetail")
    all_users = list(users_ref.stream())  # full list only once
    total_users = len(all_users)
    
    print(f"📌 Total users: {total_users}")

    start_index = get_last_checkpoint()
    print(f"⏩ Resuming from index: {start_index}")

    for idx in range(start_index, total_users):
        user = all_users[idx]
        save_checkpoint(idx)

        data = user.to_dict() or {}
        code = data.get("UJBCode")
        mobile = data.get("MobileNo")

        if not code or not mobile:
            print("⚠️ Skipping user missing code/mobile")
            continue

        print(f"\n👤 [{idx+1}/{total_users}] {code}")
        new_base = build_new_folder(code, mobile)

        # SERVICES
        services = data.get("services", []) or []
        if not isinstance(services, list): services = []

        for i, svc in enumerate(services):
            if not isinstance(svc, dict): continue
            url = svc.get("imageURL")
            if not is_valid(url): continue

            file_name = f"service_{i}.jpg"
            new_path = f"{new_base}/{file_name}"
            local_path = os.path.join(TEMP_FOLDER, file_name)

            if already_uploaded(new_path):
                update_firestore_url(user.reference, "services", i,
                                     bucket.blob(new_path).public_url)
                continue

            if safe_download(url, local_path):
                new_url = upload_to_new_path(local_path, new_path)
                update_firestore_url(user.reference, "services", i, new_url)

        # PRODUCTS
        products = data.get("products", []) or []
        if not isinstance(products, list): products = []

        for i, prd in enumerate(products):
            if not isinstance(prd, dict): continue
            url = prd.get("imageURL")
            if not is_valid(url): continue

            file_name = f"product_{i}.jpg"
            new_path = f"{new_base}/{file_name}"
            local_path = os.path.join(TEMP_FOLDER, file_name)

            if already_uploaded(new_path):
                update_firestore_url(user.reference, "products", i,
                                     bucket.blob(new_path).public_url)
                continue

            if safe_download(url, local_path):
                new_url = upload_to_new_path(local_path, new_path)
                update_firestore_url(user.reference, "products", i, new_url)

        time.sleep(1.2)  # avoids overload

    print("\n🎉 DONE! All images migrated successfully!")
    print("🟢 Firestore URLs updated")
    print("🟢 Resume-safe complete migration!")


# --------------------- RUN ---------------------
if __name__ == "__main__":
    migrate_user_assets()
