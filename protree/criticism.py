"""Criticisms in the sense of MMD-critic (Kim, Khanna & Koyejo, NeurIPS 2016) with the tree kernel.

The kernel is the one behind protree's tree distance: k(x, z) = share of trees in which x and z reach the same leaf
(= 1 - tree distance). Every function takes leaf-index arrays of shape (n_points, n_trees), so the model is read once
per point. Means of the kernel are computed from per-tree leaf counts, in O(n * n_trees) instead of O(n^2 * n_trees).

- witness(x) = mean_j k(x, data_j) - mean_p k(x, prototype_p): positive where the data are denser than the prototypes
  (missed regions), negative where the prototypes over-represent the data.
- criticisms: greedy maximisation of sum |witness| + log det K_CC (the paper's diversity regulariser).
- mmd2: squared MMD between the data and the prototypes (biased V-statistic, as in MMD-critic).
"""
from __future__ import annotations

import numpy as np


def _leaf_mean(points: np.ndarray, reference: np.ndarray) -> np.ndarray:
    """mean over reference r of k(point, r), for every point."""
    n, n_trees = points.shape[0], points.shape[1] if points.ndim == 2 else 0
    if len(reference) == 0 or n == 0:
        return np.zeros(n)
    total = np.zeros(n)
    for t in range(n_trees):
        leaves, counts = np.unique(reference[:, t], return_counts=True)
        pos = np.searchsorted(leaves, points[:, t])
        pos = np.clip(pos, 0, len(leaves) - 1)
        total += np.where(leaves[pos] == points[:, t], counts[pos], 0)
    return total / (n_trees * len(reference))


EMPTY_TREE_LEAF = -1  # leaf index used for a tree ARF has just reset (no root): leaf ids are id()s, never negative


def leaf_array(leaves) -> np.ndarray:
    """Leaf-index matrix as int64. predict_leaf_one gives None for a tree without a root; the tree distance treats
    None == None as the same leaf, so every such point gets the same index here."""
    a = np.asarray(leaves)
    if a.dtype == object:
        a = np.where(np.equal(a, None), EMPTY_TREE_LEAF, a).astype(np.int64)
    return a


def mean_kernel(points: np.ndarray, reference: np.ndarray) -> np.ndarray:
    return _leaf_mean(leaf_array(points), leaf_array(reference))


def witness(points: np.ndarray, data: np.ndarray, prototypes: np.ndarray) -> np.ndarray:
    return mean_kernel(points, data) - mean_kernel(points, prototypes)


def mmd2(data: np.ndarray, prototypes: np.ndarray) -> float:
    data, prototypes = np.asarray(data), np.asarray(prototypes)
    if len(data) == 0 or len(prototypes) == 0:
        return 0.0
    return float(mean_kernel(data, data).mean() - 2 * mean_kernel(data, prototypes).mean()
                 + mean_kernel(prototypes, prototypes).mean())


def select_criticisms(leaves: np.ndarray, witness_values: np.ndarray, m: int, regularise: bool = True) -> list[int]:
    """Indices of up to m criticisms, chosen greedily as in MMD-critic.

    With the regulariser, adding candidate c to the chosen set S multiplies det K_SS by 1 - k_cS K_SS^-1 k_Sc,
    so the gain is |w_c| + log(1 - k_cS K_SS^-1 k_Sc); a point that repeats a chosen one gains -inf."""
    leaves = leaf_array(leaves)
    score = np.abs(np.asarray(witness_values, dtype=float))
    chosen: list[int] = []
    for _ in range(min(m, len(leaves))):
        gain = score.copy()
        if regularise and chosen:
            k_cs = (leaves[:, None, :] == leaves[chosen][None, :, :]).mean(axis=2)  # (n, |S|)
            k_ss = k_cs[chosen]
            q = np.einsum("ij,jk,ik->i", k_cs, np.linalg.pinv(k_ss), k_cs)
            with np.errstate(divide="ignore"):
                gain = gain + np.log(np.clip(1 - q, 0, None))
            gain[np.isclose(1 - q, 0)] = -np.inf
        gain[chosen] = -np.inf
        best = int(np.argmax(gain))
        if not np.isfinite(gain[best]):
            break
        chosen.append(best)
    return chosen
