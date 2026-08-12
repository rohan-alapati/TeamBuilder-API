from app.ingestion.smogon_client import fetch_gen9_sets


def main() -> None:
    print("Fetching Smogon Gen 9 sets (all tiers)...")
    fetch_gen9_sets()
    print("Done.")


if __name__ == "__main__":
    main()
