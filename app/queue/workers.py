from ..db.collections.files import file_collection
from bson import ObjectId
from pdf2image import convert_from_path
import os
import dotenv
import google.generativeai as genai

dotenv.load_dotenv()
genai.configure(api_key=os.getenv("api_key"))

# Use Gemini model
model = genai.GenerativeModel("gemini-2.5-flash")


def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return image_file.read()


async def process(id: str, file_path: str):
    await file_collection.update_one({"_id": ObjectId(id)}, {
      "$set": {
          "status": "processing"
      }
    })
    await file_collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": "converting to images"}}
    )
    pages = convert_from_path(file_path)
    images = []
    for i, page in enumerate(pages):
        image_save_path = f"/mnt/uploads/images/{id}/image-{i}.jpg"
        os.makedirs(os.path.dirname(image_save_path), exist_ok=True)
        page.save(image_save_path, 'JPEG')
        images.append(image_save_path)
    await file_collection.update_one(
        {"_id": ObjectId(id)},
        {"$set": {"status": "converting to images success"}}
    )
    image_bytes_list = [encode_image(img) for img in images]

    # Prepare Gemini input (text + image)
    parts = [
        "Based on the resume below, roast this resume"
    ]

    # Add first image (or loop if you want all pages)
    parts.append({
        "mime_type": "image/jpeg",
        "data": image_bytes_list[0],
    })
    response = model.generate_content(parts)

    # Extract text
    result_text = response.text

    await file_collection.update_one(
        {"_id": ObjectId(id)},
        {
            "$set": {
                "status": "processed",
                "result": result_text
            }
        }
    )
