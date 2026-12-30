"""Upload existing catalogue images to Cloudinary and save their HTTPS URLs.

Run from the project root after deploying the code and setting the three
CLOUDINARY_* environment variables on the hosting service:
    python -m database.migrate_images_to_cloudinary

The script updates the database configured by config.py (the same database
used by the running application). Existing HTTP(S) URLs are left untouched.
"""
from pathlib import Path

import cloudinary
import cloudinary.uploader

from config import Config
from database.db import execute_query, get_db_engine, query_all


PROJECT_ROOT = Path(__file__).resolve().parents[1]
IMAGE_ROOT = PROJECT_ROOT / "static" / "images"


def configure_cloudinary():
    missing = [
        key
        for key, value in (
            ("CLOUDINARY_CLOUD_NAME", Config.CLOUDINARY_CLOUD_NAME),
            ("CLOUDINARY_API_KEY", Config.CLOUDINARY_API_KEY),
            ("CLOUDINARY_API_SECRET", Config.CLOUDINARY_API_SECRET),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            "Missing Cloudinary environment variables: " + ", ".join(missing)
        )
    cloudinary.config(
        cloud_name=Config.CLOUDINARY_CLOUD_NAME,
        api_key=Config.CLOUDINARY_API_KEY,
        api_secret=Config.CLOUDINARY_API_SECRET,
        secure=True,
    )


def upload_catalogue_images(table, id_column, image_column, folder):
    rows = query_all(
        f"SELECT {id_column}, {image_column} FROM {table} ORDER BY {id_column}"
    )
    uploaded = skipped = failed = 0

    for row in rows:
        record_id = row[id_column]
        image_value = (row[image_column] or "").strip()
        if not image_value:
            print(f"SKIP {table} #{record_id}: image field is empty")
            skipped += 1
            continue
        if image_value.startswith(("https://", "http://")):
            print(f"SKIP {table} #{record_id}: already uses a URL")
            skipped += 1
            continue

        # Older catalogue values may contain a leading 'images/' prefix.
        relative = image_value.replace("\\", "/").lstrip("/")
        if relative.startswith("images/"):
            relative = relative[len("images/"):]
        local_path = (IMAGE_ROOT / relative).resolve()
        if IMAGE_ROOT.resolve() not in local_path.parents or not local_path.is_file():
            print(f"FAIL {table} #{record_id}: local image not found: {image_value}")
            failed += 1
            continue

        try:
            result = cloudinary.uploader.upload(
                str(local_path),
                folder=folder,
                public_id=f"{table}_{record_id}",
                overwrite=True,
                resource_type="image",
                use_filename=False,
                unique_filename=False,
            )
            secure_url = result.get("secure_url")
            if not secure_url:
                raise RuntimeError("Cloudinary did not return a secure URL")
            execute_query(
                f"UPDATE {table} SET {image_column} = %s WHERE {id_column} = %s",
                (secure_url, record_id),
            )
            print(f"OK {table} #{record_id}: uploaded")
            uploaded += 1
        except Exception as exc:
            print(f"FAIL {table} #{record_id}: {exc}")
            failed += 1

    return uploaded, skipped, failed


def main():
    configure_cloudinary()
    engine = get_db_engine()
    print(f"Using database engine: {engine}")
    if engine != "mysql":
        raise SystemExit("STOP: MySQL is not connected. Migration cancelled to protect your data.")
    print("Uploading category images...")
    category_counts = upload_catalogue_images(
        "categories", "id", "image_file", "clay-cart/categories"
    )
    print("Uploading product images...")
    product_counts = upload_catalogue_images(
        "products", "id", "image_url", "clay-cart/products"
    )

    total_uploaded = category_counts[0] + product_counts[0]
    total_skipped = category_counts[1] + product_counts[1]
    total_failed = category_counts[2] + product_counts[2]
    print("\nCloudinary migration summary")
    print(f"Uploaded: {total_uploaded}")
    print(f"Skipped:  {total_skipped}")
    print(f"Failed:   {total_failed}")
    if total_failed:
        raise SystemExit("Some images could not be migrated. Review the FAIL lines above.")


if __name__ == "__main__":
    main()
