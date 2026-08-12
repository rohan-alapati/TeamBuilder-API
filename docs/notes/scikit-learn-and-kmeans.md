# scikit-learn and k-means clustering

## The problem this solves

You want to group Pokémon into archetypes (wall, sweeper, tank, ...) by their base
stats, but you don't want to hand-write the boundaries ("if HP > X and Speed < Y..."
). **k-means** is an *unsupervised* algorithm: given a pile of points in some
feature space and a number *k*, it finds *k* groups of points that are close
together, with no labels or "correct answer" provided ahead of time - the grouping
itself is what you're asking for.

## The actual algorithm

1. Place *k* centroids (group centers) in feature space - `scikit-learn` does this
   somewhat cleverly by default (`k-means++` initialization), not purely randomly.
2. **Assign step**: every data point joins whichever centroid is nearest (plain
   Euclidean distance).
3. **Update step**: recompute each centroid as the *mean* of all points currently
   assigned to it - hence "k-*means*."
4. Repeat steps 2-3 until assignments stop changing (or a max iteration count hits).

That's the whole algorithm. The output is one cluster id per input point, plus the
final centroid positions.

## Why feature scaling matters here specifically

This project's feature vector per Pokémon is 6 base stats (HP, Atk, Def, SpA, SpD,
Spe). k-means measures *raw* distance between points - if one stat happened to have
a wider numeric spread than the others, it would dominate the distance calculation
and silently outweigh the rest, not because it's actually more important, just
because of its scale. `StandardScaler` (subtract the mean, divide by standard
deviation, per column) puts every stat on the same footing before clustering:

```python
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

X = ...  # shape (1025, 6) - one row per Pokemon, columns = the 6 base stats
X_scaled = StandardScaler().fit_transform(X)
```

## Choosing k

There's no single "correct" k - two complementary ways to pick a defensible one:

- **Domain intuition**: guess based on real archetypes you already recognize
  (physical wall, special wall, physical sweeper, special sweeper, bulky
  attacker/tank, glass cannon - roughly 5-6).
- **Elbow method**: fit k-means for a range of k values, plot `.inertia_` (sum of
  squared distances from each point to its assigned centroid) against k. Inertia
  always decreases as k increases (trivially, k = 1025 gives 0), so you're looking
  for where the curve stops dropping steeply - the "elbow."
- **Silhouette score** (`sklearn.metrics.silhouette_score`): measures how much
  closer each point is to its own cluster than to the next-nearest one, from -1
  (badly clustered) to 1 (well-separated). Gives a single number per candidate k to
  compare, rather than eyeballing a curve.

## Two non-obvious parameters worth knowing

```python
kmeans = KMeans(n_clusters=6, random_state=42, n_init=10)
labels = kmeans.fit_predict(X_scaled)   # cluster id per Pokemon
centroids = kmeans.cluster_centers_     # shape (6, 6) - one centroid per cluster
```

- `random_state` - centroid initialization involves randomness, so without a fixed
  seed, re-running the fit could assign *different cluster numbers* to the same
  conceptual groups run-to-run (confusing when you're trying to consistently label
  "cluster 3 = wall" across re-fits).
- `n_init` - k-means can converge to a bad local optimum depending on where
  centroids start; scikit-learn actually runs the *entire* algorithm this many
  times with different initializations and keeps whichever result has the lowest
  inertia, largely automatically.

## Interpreting clusters - the part that's manual

k-means hands you cluster *numbers*, not names. You look at each cluster's centroid
(its average stat profile, `kmeans.cluster_centers_[i]`) and *you* decide what to
call it - centroid with high average Def/SpD, low Speed → "wall." This is normal for
unsupervised learning: the model finds structure, a human assigns meaning to it.

## How this fits into this project

Every Pokémon's cluster is fixed once all 1025 species are known - clustering runs
*once*, offline, the same shape as the PokéAPI/Smogon ingestion pipelines (see
[../schema.md](../schema.md)): a fit script computes cluster labels and writes them
into a new table. The running FastAPI app never imports `scikit-learn` at all - it
just reads a `cluster_id`/label column like any other stored data. `scikit-learn`
and `numpy` are a *fit-time* dependency, not a runtime one.

## Further reading

- [scikit-learn KMeans docs](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html)
- [scikit-learn clustering user guide](https://scikit-learn.org/stable/modules/clustering.html#k-means)
