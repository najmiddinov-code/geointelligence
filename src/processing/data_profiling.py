import json

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

BRONZE_PATH = ROOT / "data/bronze/uzobmen"

snapshots = []

for file in BRONZE_PATH.rglob("metadata.json"):

    metadata = json.loads(
        file.read_text(encoding="utf-8")
    )

    if metadata.get("status") == "COMPLETE":
        snapshots.append(file.parent)

if not snapshots:
    raise ValueError("Complete snapshot topilmadi")

latest_snapshot = max(
    snapshots,
    key=lambda x: x.name
)

print("Latest snapshot:", latest_snapshot)

# Barcha JSON fayllarni topish
files = list(latest_snapshot.rglob("*.json"))

print("Jami JSON fayllar:", len(files))

# Texnik fayllarni ajratib tashlash
files = [
    file for file in files
    if file.name not in [
        "metadata.json",
        "map_config.json",
        "points.json"
    ]
]

print("Tashkilotlar fayllari:", len(files))

if not files:
    raise ValueError("Tashkilotlar JSON fayllari topilmadi")

# Data Profiling
for file in sorted(files):

    with file.open(encoding="utf-8") as f:
        data = json.load(f)

    print("\n" + "=" * 60)

    print("Organization:", file.stem)
    print("Category:", file.parent.name)
    print("Keys:", list(data.keys()))

    for key, value in data.items():

        if isinstance(value, list):

            print(f"{key}: {len(value)} rows")

            if value:
                print("First record:", value[0])