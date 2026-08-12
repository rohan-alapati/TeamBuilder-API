from app.ingestion.transform_smogon import normalize_name, resolve_move_slot, resolve_pokemon_id


def test_normalize_simple_names():
    assert normalize_name("Kingambit") == "kingambit"
    assert normalize_name("Great Tusk") == "great-tusk"
    assert normalize_name("Tapu Koko") == "tapu-koko"


def test_normalize_punctuation():
    assert normalize_name("Farfetch'd") == "farfetchd"
    assert normalize_name("Mr. Mime") == "mr-mime"
    assert normalize_name("Type: Null") == "type-null"


def test_normalize_already_hyphenated():
    assert normalize_name("Nidoran-F") == "nidoran-f"
    assert normalize_name("Ogerpon-Wellspring") == "ogerpon-wellspring"


def test_resolve_pokemon_id_exact_match():
    pool = {"kingambit": 983, "great-tusk": 984}
    assert resolve_pokemon_id("kingambit", pool) == 983


def test_resolve_pokemon_id_prefix_fallback():
    # our DB stores this species' default form under a suffixed slug
    pool = {"landorus-incarnate": 645}
    assert resolve_pokemon_id("landorus", pool) == 645


def test_resolve_pokemon_id_no_match_returns_none():
    pool = {"kingambit": 983}
    assert resolve_pokemon_id("some-fakemon", pool) is None


def test_resolve_move_slot_single_candidate():
    move_id_by_name = {"swords-dance": 14}
    learnset = {14}
    assert resolve_move_slot(["Swords Dance"], move_id_by_name, learnset) == 14


def test_resolve_move_slot_slash_option_prefers_first_learnable():
    move_id_by_name = {"kowtow-cleave": 1, "low-kick": 2}
    learnset = {1, 2}
    assert resolve_move_slot(["Kowtow Cleave", "Low Kick"], move_id_by_name, learnset) == 1


def test_resolve_move_slot_falls_back_when_first_option_not_learnable():
    move_id_by_name = {"kowtow-cleave": 1, "low-kick": 2}
    learnset = {2}  # this Pokemon can't actually learn kowtow-cleave in our data
    assert resolve_move_slot(["Kowtow Cleave", "Low Kick"], move_id_by_name, learnset) == 2


def test_resolve_move_slot_returns_none_if_nothing_qualifies():
    move_id_by_name = {"kowtow-cleave": 1}
    learnset: set[int] = set()
    assert resolve_move_slot(["Kowtow Cleave"], move_id_by_name, learnset) is None
