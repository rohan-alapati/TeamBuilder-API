import json

from app.core.db import SessionLocal
from app.ingestion.client import RAW_DIR
from app.ingestion.transform_smogon import load_smogon_sets


def main() -> None:
    raw_data = json.loads((RAW_DIR / "smogon" / "gen9.json").read_text())

    session = SessionLocal()
    try:
        print("Loading Smogon sets...")
        load_smogon_sets(session, raw_data)
    finally:
        session.close()
    print("Done.")


if __name__ == "__main__":
    main()
