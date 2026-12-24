import requests
import shutil
import time
from pathlib import Path

target = Path("assets/images/circuit_Suzuka.jpg")
backup = Path("assets/circuit_backup/circuit_Suzuka.jpg")

title = "File:Suzuka International Racing Course, July 10, 2018 SkySat (cropped).jpg"
api = "https://commons.wikimedia.org/w/api.php"

headers = {
    "User-Agent": "APEX-Portfolio/1.0 (educational project)"
}

if backup.exists():
    shutil.copy2(backup, target)

params = {
    "action": "query",
    "format": "json",
    "titles": title,
    "prop": "imageinfo",
    "iiprop": "url",
    "iiurlwidth": 1200
}

for attempt in range(5):
    try:
        r = requests.get(api, params=params, headers=headers, timeout=30)
        r.raise_for_status()
        info = next(iter(r.json()["query"]["pages"].values()))["imageinfo"][0]
        url = info.get("thumburl") or info["url"]

        time.sleep(10 * (attempt + 1))

        img = requests.get(url, headers=headers, timeout=60)
        img.raise_for_status()

        if not img.content.startswith(b"\xff\xd8"):
            raise RuntimeError("Not a valid JPEG")

        temp = target.with_suffix(".tmp")
        temp.write_bytes(img.content)
        temp.replace(target)

        print("SUCCESS! Suzuka image replaced.")
        print("File:", target)
        print("Licence: CC BY-SA 4.0")
        print("Credit: Planet Labs, Inc.")
        print("Source: https://commons.wikimedia.org/wiki/" +
              title.replace(" ", "_"))
        break

    except requests.RequestException as e:
        print(f"Attempt {attempt + 1}/5: {e}")
        if attempt == 4:
            print("Download failed. Original image remains available.")
