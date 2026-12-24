
"""Download freely licensed photos from Wikipedia/Wikimedia Commons."""

import sys
import json
import re
import time
import html
from pathlib import Path
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

import requests

sys.path.insert(0, str(Path(__file__).parents[1]))

from f1dna import config as C


# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------

S = requests.Session()

S.headers.update({
    "User-Agent": (
        "APEX/1.0 (educational Formula 1 telemetry project; "
        "Wikimedia Commons image downloader)"
    )
})

API_DELAY = 3
MAX_RETRIES = 5


# ------------------------------------------------------------
# REQUEST HANDLING
# ------------------------------------------------------------

def request_with_retry(url, params=None, timeout=30, is_api=False):

    for attempt in range(MAX_RETRIES):

        if is_api:
            time.sleep(API_DELAY)

        try:
            response = S.get(
                url,
                params=params,
                timeout=timeout
            )

            if response.status_code == 429 or response.status_code >= 500:

                if attempt == MAX_RETRIES - 1:
                    response.raise_for_status()

                retry_after = response.headers.get("Retry-After")

                if retry_after:
                    try:
                        delay = float(retry_after)
                    except ValueError:
                        try:
                            retry_date = parsedate_to_datetime(retry_after)

                            delay = max(
                                0,
                                (
                                    retry_date - datetime.now(timezone.utc)
                                ).total_seconds()
                            )

                        except Exception:
                            delay = 10 * (2 ** attempt)

                else:
                    delay = 10 * (2 ** attempt)

                print(
                    f"Rate limited/server error. "
                    f"Retrying in {delay:.0f} seconds "
                    f"({attempt + 1}/{MAX_RETRIES})..."
                )

                time.sleep(delay)
                continue

            response.raise_for_status()
            return response

        except requests.RequestException:

            if attempt == MAX_RETRIES - 1:
                raise

            delay = 10 * (2 ** attempt)

            print(
                f"Request failed. Retrying in {delay} seconds..."
            )

            time.sleep(delay)

    raise RuntimeError("Maximum request retries exceeded.")


def get_json(url, **params):

    response = request_with_retry(
        url,
        params={
            "format": "json",
            "action": "query",
            "redirects": 1,
            **params
        },
        is_api=True
    )

    return response.json()


# ------------------------------------------------------------
# IMAGE LOOKUP
# ------------------------------------------------------------

def get_image_info(title):

    wikipedia = get_json(
        "https://en.wikipedia.org/w/api.php",
        titles=title,
        prop="pageimages",
        piprop="name",
        pilicense="free"
    )

    pages = wikipedia.get("query", {}).get("pages", {})

    if not pages:
        raise ValueError("Wikipedia page not found.")

    page = next(iter(pages.values()))

    image_name = page.get("pageimage")

    if not image_name:
        raise ValueError("No suitable page image found.")

    commons = get_json(
        "https://commons.wikimedia.org/w/api.php",
        titles=f"File:{image_name}",
        prop="imageinfo",
        iiprop="url|extmetadata",
        iiurlwidth=1280
    )

    pages = commons.get("query", {}).get("pages", {})

    if not pages:
        raise ValueError("Wikimedia Commons file not found.")

    file_page = next(iter(pages.values()))

    imageinfo = file_page.get("imageinfo", [])

    if not imageinfo:
        raise ValueError("No image information available.")

    return imageinfo[0]


# ------------------------------------------------------------
# ATTRIBUTION
# ------------------------------------------------------------

def clean_metadata(value):

    value = re.sub(r"<.*?>", "", value or "")

    return html.unescape(value).strip()


# ------------------------------------------------------------
# ASSET COLLECTION
# ------------------------------------------------------------

jobs = {
    f"driver_{key}": value["article"]
    for key, value in C.DRIVERS.items()
}

jobs.update({
    f"car_{key}": value[2]
    for key, value in C.TEAMS.items()
})

jobs.update({
    f"circuit_{key}": value
    for key, value in C.CIRCUITS.items()
})

jobs["hero"] = "Ferrari SF-24"

C.IMG.mkdir(parents=True, exist_ok=True)

credits_file = C.IMG / "credits.json"

if credits_file.exists():

    credits = json.loads(
        credits_file.read_text(encoding="utf-8")
    )

else:
    credits = {}


# ------------------------------------------------------------
# DOWNLOAD
# ------------------------------------------------------------

total = len(jobs)

print("\nAPEX IMAGE COLLECTION")
print(f"Total image slots: {total}")
print("-" * 50)

for index, (key, title) in enumerate(jobs.items(), start=1):

    image_path = C.IMG / f"{key}.jpg"

    # Skip only if both image and attribution already exist.
    if image_path.exists() and key in credits:

        print(f"[{index}/{total}] already exists: {key}")
        continue

    print(f"\n[{index}/{total}] Fetching: {key}")

    try:

        info = get_image_info(title)

        metadata = info.get("extmetadata", {})

        licence = metadata.get(
            "LicenseShortName", {}
        ).get("value", "")

        # Accept Creative Commons, Public Domain and OGL licences.
        if not re.search(
            r"(CC|Public domain|OGL)",
            licence,
            re.I
        ):

            print(
                f"Skipped: no recognised free licence ({licence})"
            )
            continue

        image_url = info.get("thumburl") or info.get("url")

        if not image_url:
            raise ValueError("No image download URL found.")

        # Download only if the image is missing.
        if not image_path.exists():

            response = request_with_retry(
                image_url,
                timeout=60
            )

            content_type = response.headers.get(
                "Content-Type", ""
            )

            if not content_type.startswith("image/"):

                raise ValueError(
                    f"Unexpected content type: {content_type}"
                )

            image_path.write_bytes(response.content)

        # Save attribution information.
        credits[key] = {
            "author": clean_metadata(
                metadata.get("Artist", {}).get(
                    "value", "Unknown"
                )
            ),
            "licence": licence,
            "source": info.get("descriptionurl", "")
        }

        credits_file.write_text(
            json.dumps(
                credits,
                indent=2,
                ensure_ascii=False
            ),
            encoding="utf-8"
        )

        print(f"Downloaded/verified: {key}")
        print(f"Licence: {licence}")

    except Exception as error:

        print(f"Unavailable: {key} — {error}")


# ------------------------------------------------------------
# SUMMARY
# ------------------------------------------------------------

filled = sum(
    1
    for key in jobs
    if (C.IMG / f"{key}.jpg").exists()
)

print("\n" + "=" * 50)
print("APEX IMAGE COLLECTION COMPLETE")
print(f"Images present: {filled}/{total}")
print(f"Images missing: {total - filled}")
print(f"Credits saved: {credits_file}")
print("=" * 50)
