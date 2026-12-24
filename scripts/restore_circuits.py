import shutil
from pathlib import Path

backup_dir = Path("assets/circuit_backup")
image_dir = Path("assets/images")

circuits = [
    "Monaco",
    "Monza",
    "Silverstone",
    "Spa",
    "Suzuka",
]

for circuit in circuits:
    filename = f"circuit_{circuit}.jpg"
    backup = backup_dir / filename
    target = image_dir / filename

    if backup.exists():
        shutil.copy2(backup, target)
        print(f"RESTORED: {filename}")
    else:
        print(f"BACKUP NOT FOUND: {filename}")

print("\nRestoration finished.")
