"""Fits k-means clusters over Pokemon base stats and writes archetype labels to the
DB. Offline, one-shot - same shape as app/ingestion/'s scripts, but no network call
at all: reads already-ingested Pokemon data, writes computed labels back.

Only this script imports scikit-learn/numpy; the running API never does - see
docs/notes/scikit-learn-and-kmeans.md.

k=6 and the cluster->label mapping were chosen by inspecting real centroids and
cross-referencing Smogon's competitive terminology (Physical/Special/Mixed Sweeper,
Wall, Tank) against representative Pokemon per cluster - see docs/coverage-engine.md.
CLUSTER_LABELS is NOT guaranteed stable across re-fits with a different
N_CLUSTERS/RANDOM_STATE or a materially different Pokemon dataset (e.g. after
ingesting alternate forms) - re-inspect centroids before trusting it blindly again.
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.ingestion.transform import upsert
from app.models import Pokemon, PokemonArchetype

STAT_NAMES = ["hp", "attack", "defense", "special_attack", "special_defense", "speed"]
N_CLUSTERS = 6
RANDOM_STATE = 42

CLUSTER_LABELS = {
    0: "Mixed Sweeper",
    1: "Elite All-Rounder",
    2: "Physical Attacker",
    3: "Tank",
    4: "Special Wall",
    5: "Weak/Balanced",
}


def fit_and_load(session: Session) -> None:
    pokemon = session.execute(select(Pokemon)).scalars().all()
    X = np.array([[getattr(p, stat) for stat in STAT_NAMES] for p in pokemon])

    X_scaled = StandardScaler().fit_transform(X)
    kmeans = KMeans(n_clusters=N_CLUSTERS, random_state=RANDOM_STATE, n_init=10)
    cluster_ids = kmeans.fit_predict(X_scaled)

    rows = [
        {"pokemon_id": p.id, "cluster_id": int(cluster_id), "label": CLUSTER_LABELS[int(cluster_id)]}
        for p, cluster_id in zip(pokemon, cluster_ids)
    ]
    upsert(session, PokemonArchetype, rows, ["pokemon_id"])


def main() -> None:
    session = SessionLocal()
    try:
        print("Fitting archetype clusters...")
        fit_and_load(session)
    finally:
        session.close()
    print("Done.")


if __name__ == "__main__":
    main()
