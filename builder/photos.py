# photos.py
# Makes small copies of the photos for the web app.
# The originals are several MB each, too heavy to load on a phone.

from PIL import Image, ImageOps

MAX_SIZE = (1200, 1200)  # the longest side, in pixels


def save_small_copy(source, copy):
    """Save a smaller JPEG. The location and time inside the original are not copied."""
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image)  # turn it the right way up
        image.thumbnail(MAX_SIZE)  # shrinks only, and keeps the shape
        image.convert("RGB").save(copy, "JPEG", quality=80)


def export_photos(places, source_dir, out_dir):
    """Copy every place's photos to out_dir, and point the places to the copies."""
    # Start fresh, so photos removed from the database also leave the app.
    out_dir.mkdir(exist_ok=True)
    for old_copy in out_dir.glob("*.jpg"):
        old_copy.unlink()

    for place in places:
        copies = []
        for path in place["photos"]:
            source = source_dir / path
            if not source.exists():
                print(f"{place['name']}: photo not found: {path}")
                continue

            copy = out_dir / f"{source.stem}.jpg"
            save_small_copy(source, copy)
            copies.append(f"{out_dir.name}/{copy.name}")
        place["photos"] = copies
