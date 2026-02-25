import firebase_admin
from firebase_admin import credentials, storage
import os

# 🔹 Initialize Firebase
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred, {
    'storageBucket': 'monthlymeetingapp.appspot.com'
})

bucket = storage.bucket()

# 🔹 Folder containing your PPTs
LOCAL_FOLDER = "ppts"   # Create a local folder with all PPTs

# 🔹 Upload all PPT files
for filename in os.listdir(LOCAL_FOLDER):
    if filename.endswith(".pptx"):
        local_path = os.path.join(LOCAL_FOLDER, filename)
        blob = bucket.blob(f"ppts/{filename}")

        blob.upload_from_filename(local_path)
        blob.make_public()   # Makes file publicly accessible

        print(f"Uploaded: {filename}")
        print(f"Public URL: {blob.public_url}\n")

print("✅ All PPTs uploaded successfully!")
