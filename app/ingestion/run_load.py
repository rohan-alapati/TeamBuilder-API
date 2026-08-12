from app.core.db import SessionLocal
from app.ingestion.transform import (
    load_abilities,
    load_moves,
    load_pokemon,
    load_pokemon_moves,
    load_types,
)


def main() -> None:
    session = SessionLocal()
    try:
        print("Loading types...")
        load_types(session)
        print("Loading moves...")
        valid_move_ids = load_moves(session)
        print("Loading pokemon...")
        load_pokemon(session)
        print("Loading pokemon_moves...")
        load_pokemon_moves(session, valid_move_ids)
        print("Loading abilities...")
        load_abilities(session)
    finally:
        session.close()
    print("Done.")


if __name__ == "__main__":
    main()
