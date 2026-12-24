
import requests
import json
import re
import shutil
from pathlib import Path
from html import unescape

IMAGE_DIR = Path("assets/images")
BACKUP_DIR = Path("assets/circuit_backup")
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

CIRCUITS = {
    "Monaco": "Circuit de Monaco",
    "Monza": "Autodromo Nazionale Monza",
    "Silverstone": "Silverstone Circuit",
    "Spa": "Circuit de Spa-Francorchamps",
    "Suzuka": "Suzuka International Racing Course",
}

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {
    "User-Agent": "APEX-F1-Portfolio/1.0 (educational project)"
}

session = requests.Session()
session.headers.update(HEADERS)


def clean(value):
    value = re.sub(r"<.*?>", "", value or "")
    return unescape(value).strip()


def find_image(query):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": 6,
        "gsrsearch": query,
        "gsrlimit": 50,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
        "iiurlwidth": 1800,
    }

    response = session.get(API, params=params, timeout=30)
    response.raise_for_status()

    pages = response.json().get("query", {}).get("pages", {})

    candidates = []

    for page in pages.values():
        info = page.get("imageinfo", [{}])[0]
        meta = info.get("extmetadata", {})

        title = page.get("title", "")

        if re.search(r"logo|flag|map|diagram", title, re.I):
            continue

        licence = clean(
            meta.get("LicenseShortName", {}).get("value", "")
        )

        if not re.search(
            r"CC BY|CC0|Public domain|OGL|PD-",
            licence,
            re.I
        ):
            continue

        width = info.get("width", 0)
        height = info.get("height", 0)

        if width < 1000 or height < 500:
            continue

        if width / height < 1.25:
            continue

        url = info.get("thumburl") or info.get("url")

        if not url:
            continue

        candidates.append({
            "title": title,
            "url": url,
            "licence": licence,
            "artist": clean(
                meta.get("Artist", {}).get("value", "Unknown")
            ),
            "description": clean(
                meta.get("ImageDescription", {}).get("value", "")
            ),
            "width": width,
            "height": height,
        })

    return candidates[0] if candidates else None


credits = {}
success = 0

for circuit, query in CIRCUITS.items():

    filename = IMAGE_DIR / f"circuit_{circuit}.jpg"
    backup = BACKUP_DIR / filename.name

    print(f"\nSearching for {circuit}...")

    try:
        result = find_image(query)

        if not result:
            print(f"No suitable licensed image found for {circuit}")
            continue

        image_response = session.get(
            result["url"],
            timeout=60
        )
        image_response.raise_for_status()

        content = image_response.content
        content_type = image_response.headers.get(
            "Content-Type", ""
        )

        if not content_type.startswith("image/"):
            print(f"Invalid image response for {circuit}")
            continue

        if not (
            content.startswith(b"\xff\xd8")
            or content.startswith(b"\x89PNG")
            or content.startswith(b"RIFF")
        ):
            print(f"Invalid image data for {circuit}")
            continue

        # Preserve the original before replacing it.
        if filename.exists() and not backup.exists():
            shutil.copy2(filename, backup)

        filename.write_bytes(content)

        credits[filename.name] = {
            "source": "Wikimedia Commons",
            "title": result["title"],
            "artist": result["artist"],
            "license": result["licence"],
            "description": result["description"],
            "source_url": (
                "https://commons.wikimedia.org/wiki/"
                + requests.utils.quote(
                    result["title"].replace(" ", "_")
                )
            ),
        }

        success += 1

        print(f"SUCCESS: {filename.name}")
        print(f"Source: {result['title']}")
        print(f"Licence: {result['licence']}")
        print(f"Resolution: {result['width']} x {result['height']}")

    except Exception as error:
        print(f"FAILED: {circuit}: {error}")


if credits:
    credit_file = IMAGE_DIR / "circuit_credits.json"

    credit_file.write_text(
        json.dumps(credits, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

print(f"\nCompleted: {success}/5 circuits replaced.")
print("Original images are backed up in assets/circuit_backup.")
