from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_DIR / "lightning_logs"

print("\n========== TRAINING LOGS ==========")

if not LOG_DIR.exists():
    print("No lightning_logs folder found.")
    raise SystemExit

for version in LOG_DIR.glob("version_*"):
    print("\nVersion:", version.name)

    for file in version.rglob("*"):
        if file.is_file():
            print("File:", file.relative_to(PROJECT_DIR))

            if file.suffix == ".csv":
                print("\nMetrics:")
                print(file.read_text(encoding="utf-8")[:5000])

print("\n========== LOG INSPECTION COMPLETE ==========")