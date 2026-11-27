"""Visualization helpers for Phase 6 dashboard and GIS exports."""

from __future__ import annotations

from importlib import import_module

from .layers import load_raster_preview

__all__ = ["load_raster_preview", "plot_learning_curves", "plot_scatter"]


def __getattr__(name: str):
    if name in ("plot_learning_curves", "plot_scatter"):
        return getattr(import_module(".charts", __name__), name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
