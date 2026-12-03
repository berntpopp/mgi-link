"""Bounded read-only SQLite connection pool for MGIRepository (backed by genefoundry-core)."""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING

from genefoundry_core.sqlite_pool import (
    DEFAULT_MMAP_SIZE_BYTES,
    DEFAULT_POOL_SIZE,
)
from genefoundry_core.sqlite_pool import (
    ReadOnlySqlitePool as _CoreReadOnlySqlitePool,
)

from mgi_link.exceptions import DataUnavailableError

if TYPE_CHECKING:
    from pathlib import Path

_DEFAULT_POOL_SIZE = DEFAULT_POOL_SIZE

__all__ = ["ReadOnlySqlitePool", "sqlite3"]


class ReadOnlySqlitePool(_CoreReadOnlySqlitePool):
    """MGI-configured bounded read-only SQLite pool with mmap_size enabled."""

    def __init__(
        self,
        db_path: Path,
        *,
        maxsize: int = _DEFAULT_POOL_SIZE,
        mmap_size_bytes: int = DEFAULT_MMAP_SIZE_BYTES,
    ) -> None:
        self._path = db_path
        super().__init__(
            db_path,
            maxsize=maxsize,
            mmap_size_bytes=mmap_size_bytes,
            error_cls=DataUnavailableError,
            open_error_message=(
                f"Cannot open MGI database at {db_path}. Rebuild it with `make data`."
            ),
            closed_error_message="MGI database connection pool is closed.",
        )
