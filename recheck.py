import os
import requests
import time
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, storage, firestore

# --------------------- FIREBASE INIT ---------------------
cred = credentials.Certificate(r"d:\Users\Dell\Desktop\Firebasemigration\serviceAccountKey.json")
firebase_admin.initialize_app(cred, {'storageBucket': 'monthlymeetingapp.appspot.com'})

bucket = storage.bucket()
db = firestore.client()

# --------------------- SETTINGS ---------------------
TEMP_FOLDER = "temp_assets"
REPORT_FILE = "verification_report.txt"
os.makedirs(TEMP_FOLDER, exist_ok=True)

missing_storage = []
missing_firestore = []
fixed_count = 0
checked_count = 0

# --------------------- UTILS ---------------------

def safe_download(url, path):
    try:
        r = requests.get(url, timeout=15)
        if r.status_code == 200:
            with open(path, "wb") as f:
                f.write(r.content)
            return True
    except Exception:
        pass
    return False


def new_path(code, mobile):
    now = datetime.now()
    return f"UserAsset/{now.year}/{now.month:02}/{code}_{mobile}"


def update_url(ref, field, index, url):
    ref.update({f"{field}.{index}.imageURL": url})


def valid(url):
    return url and url not in ["-", "—", "", None, "null", "None"]


def exists_in_storage(path):
    return bucket.blob(path).exists()


# --------------------- MAIN ---------------------

users = list(db.collection("usersdetail").stream())
total = len(users)

print(f"\n🔍 Verifying {total} users...\n")

for idx, user in enumerate(users, start=1):
    checked_count += 1
    data = user.to_dict()
    code = data.get("UJBCode")
    mobile = data.get("MobileNo")

    if not code or not mobile:
        continue

    folder = new_path(code, mobile)
    base_folder = f"{folder}/"
    has_storage = any(blob.name.startswith(base_folder) for blob in bucket.list_blobs(prefix=folder))

    if not has_storage:
        missing_storage.append(f"{code}_{mobile}")

    services = data.get("services", []) or []
    products = data.get("products", []) or []

    for field_name, items in [("services", services), ("products", products)]:
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                continue

            url = item.get("imageURL")

            if not valid(url):  # broken or missing
                missing_firestore.append(f"{code}_{mobile} → {field_name}[{i}] missing URL")
                continue

            file_name = f"{field_name[:-1]}_{i}.jpg"
            target_path = f"{folder}/{file_name}"

            if not exists_in_storage(target_path):
                # Fix it: download + re-upload
                local = os.path.join(TEMP_FOLDER, file_name)
                if safe_download(url, local):
                    blob = bucket.blob(target_path)
                    blob.upload_from_filename(local)
                    blob.make_public()
                    update_url(user.reference, field_name, i, blob.public_url)
                    fixed_count += 1

    if idx % 50 == 0:
        print(f"📍 Progress: {idx}/{total}")

print("\n🧾 Writing report...")

# --------------------- REPORT ---------------------

with open(REPORT_FILE, "w", encoding="utf-8") as r:
    r.write("🔥 MIGRATION VERIFICATION REPORT\n\n")
    r.write(f"Total users checked: {checked_count}\n")
    r.write(f"Fixed missing images: {fixed_count}\n\n")

    r.write("❌ Users with no folder in storage:\n")
    r.write("\n".join(missing_storage) if missing_storage else "None")
    r.write("\n\n")

    r.write("⚠ Users missing Firestore URLs:\n")
    r.write("\n".join(missing_firestore) if missing_firestore else "None")

print("\n🎉 Verification Complete!")
print(f"📄 Report saved as: {REPORT_FILE}")
print(f"🔧 Auto-fixed images: {fixed_count}")
