"""First-order queen and rook spatial weights on the aligned 500 m integer grid."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SpatialWeights:
    """Sparse-friendly adjacency matrix on aligned grid cells."""

    n: int
    adjacency: str
    row_standardized: bool
    include_self: bool
    matrix: np.ndarray
    neighbor_counts: np.ndarray
    islands: int
    s0: float


def build_grid_weights(
    grid_cols: np.ndarray | list[int],
    grid_norths: np.ndarray | list[int],
    *,
    adjacency: str = "queen",
    row_standardize: bool = True,
    include_self: bool = False,
) -> SpatialWeights:
    """Construct queen or rook spatial weights from integer `(grid_col, grid_north)` indices."""
    if adjacency not in {"queen", "rook"}:
        raise ValueError("adjacency must be 'queen' or 'rook'")
    cols = np.asarray(grid_cols, dtype="int64")
    norths = np.asarray(grid_norths, dtype="int64")
    if cols.shape != norths.shape or cols.ndim != 1:
        raise ValueError("grid_cols and grid_norths must be 1D arrays of equal length")

    n = len(cols)
    coord_to_idx = {
        (int(c), int(r)): idx for idx, (c, r) in enumerate(zip(cols, norths, strict=True))
    }
    offsets = (
        [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
        if adjacency == "queen"
        else [(-1, 0), (1, 0), (0, -1), (0, 1)]
    )

    mat = np.zeros((n, n), dtype="float64")
    neighbor_counts = np.zeros(n, dtype="int64")
    for idx, (c, r) in enumerate(zip(cols, norths, strict=True)):
        count = 0
        for dc, dr in offsets:
            nbr = coord_to_idx.get((int(c) + dc, int(r) + dr))
            if nbr is not None:
                mat[idx, nbr] = 1.0
                count += 1
        neighbor_counts[idx] = count
        if include_self:
            mat[idx, idx] = 1.0

    islands = int(np.count_nonzero(neighbor_counts == 0))
    if row_standardize:
        row_sums = mat.sum(axis=1, keepdims=True)
        nonzero = row_sums[:, 0] > 0
        mat[nonzero] = mat[nonzero] / row_sums[nonzero]

    return SpatialWeights(
        n=n,
        adjacency=adjacency,
        row_standardized=row_standardize,
        include_self=include_self,
        matrix=mat,
        neighbor_counts=neighbor_counts,
        islands=islands,
        s0=float(mat.sum()),
    )
