"""Tests for bounded SQLite pool, MouseMine throttle lock, marker thread offload, and compose."""

from __future__ import annotations

import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from mgi_link.api.mousemine import MouseMineClient
from mgi_link.config import MouseMineConfig
from mgi_link.data.repository import MgiRepository
from mgi_link.exceptions import DataUnavailableError
from mgi_link.mcp.facade import create_mgi_mcp
from mgi_link.mcp.service_adapters import reset_mgi_service, set_mgi_service
from mgi_link.services.mgi_service import MgiService


def test_pool_pragmas_concurrent_reads_and_inflight_close(built_db: Path) -> None:
    repo = MgiRepository(built_db)
    try:
        with repo._connection() as conn:
            assert conn.execute("PRAGMA query_only").fetchone()[0] == 1
            assert conn.execute("PRAGMA temp_store").fetchone()[0] == 2
            assert conn.execute("PRAGMA cache_size").fetchone()[0] == -2000

        def worker(_idx: int) -> dict[str, Any] | None:
            return repo.get_marker_by_symbol("Pax6")

        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(worker, range(48)))
        assert len(results) == 48
        assert all(r is not None and r["symbol"] == "Pax6" for r in results)
        assert repo._pool._created <= 4

        entered = threading.Event()
        release = threading.Event()
        held: list[sqlite3.Connection] = []

        def holder() -> None:
            with repo._connection() as conn:
                held.append(conn)
                entered.set()
                release.wait(timeout=5.0)

        t = threading.Thread(target=holder)
        t.start()
        assert entered.wait(timeout=5.0)

        repo.close()
        release.set()
        t.join(timeout=5.0)
        assert not t.is_alive()

        with pytest.raises(sqlite3.ProgrammingError):
            held[0].execute("SELECT 1")
        with pytest.raises(DataUnavailableError):
            repo.get_marker_by_symbol("Pax6")
    finally:
        repo.close()


def test_reset_mgi_service_closes_repository(built_db: Path) -> None:
    repo = MgiRepository(built_db)
    set_mgi_service(MgiService(repo))
    try:
        reset_mgi_service()
        with pytest.raises(DataUnavailableError):
            repo.get_marker_by_symbol("Pax6")
    finally:
        reset_mgi_service()


def test_reset_mgi_service_close_false_keeps_inflight_repo_open(built_db: Path) -> None:
    repo = MgiRepository(built_db)
    set_mgi_service(MgiService(repo))
    try:
        reset_mgi_service(close=False)
        assert repo.get_marker_by_symbol("Pax6") is not None
    finally:
        repo.close()
        reset_mgi_service()


def test_pool_open_connection_closes_conn_on_pragma_error(
    built_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from mgi_link.data import pool as pool_mod

    closed = False

    class _FailingConn:
        row_factory: object = None

        def execute(self, _sql: str) -> None:
            raise sqlite3.OperationalError("boom")

        def close(self) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr(pool_mod.sqlite3, "connect", lambda *_a, **_kw: _FailingConn())
    with pytest.raises(DataUnavailableError):
        pool_mod.ReadOnlySqlitePool(built_db)
    assert closed is True


def test_mousemine_throttle_serializes_concurrent_threads() -> None:
    """C8: _throttle() must be guarded by a Lock so concurrent worker threads space requests."""
    cfg = MouseMineConfig(rate_limit_per_s=10.0)  # 100 ms minimum interval
    client = MouseMineClient(cfg)
    timestamps: list[float] = []
    ts_lock = threading.Lock()
    barrier = threading.Barrier(3)

    def call_throttle(_idx: int) -> None:
        barrier.wait(timeout=5.0)
        client._throttle()
        with ts_lock:
            timestamps.append(time.monotonic())

    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(call_throttle, range(3)))
        timestamps.sort()
        assert len(timestamps) == 3
        # Two intervals of >= 100 ms (allow small scheduler tolerance).
        assert timestamps[-1] - timestamps[0] >= 0.18
    finally:
        client.close()


async def test_marker_tools_offload_to_worker_thread(built_db: Path) -> None:
    """C8: resolve_marker, get_marker, and search_markers run off the asyncio event-loop thread."""
    repo = MgiRepository(built_db)
    svc = MgiService(repo)
    loop_tid = threading.get_ident()
    observed: dict[str, int] = {}

    orig_resolve = svc.resolve
    orig_get = svc.get_marker
    orig_search = svc.search

    def tracked_resolve(*args: Any, **kwargs: Any) -> dict[str, Any]:
        observed["resolve"] = threading.get_ident()
        return orig_resolve(*args, **kwargs)

    def tracked_get(*args: Any, **kwargs: Any) -> dict[str, Any]:
        observed["get_marker"] = threading.get_ident()
        return orig_get(*args, **kwargs)

    def tracked_search(*args: Any, **kwargs: Any) -> dict[str, Any]:
        observed["search"] = threading.get_ident()
        return orig_search(*args, **kwargs)

    svc.resolve = tracked_resolve  # type: ignore[method-assign]
    svc.get_marker = tracked_get  # type: ignore[method-assign]
    svc.search = tracked_search  # type: ignore[method-assign]

    set_mgi_service(svc)
    try:
        mcp = create_mgi_mcp()
        await mcp.call_tool("resolve_marker", {"query": "Pax6"})
        await mcp.call_tool("get_marker", {"query": "Pax6"})
        await mcp.call_tool("search_markers", {"query": "Pax6"})
        assert set(observed) == {"resolve", "get_marker", "search"}
        assert all(tid != loop_tid for tid in observed.values())
    finally:
        reset_mgi_service()


def test_npm_compose_declares_allowed_origins() -> None:
    text = Path("docker/docker-compose.npm.yml").read_text(encoding="utf-8")
    assert 'MGI_LINK_ALLOWED_ORIGINS=["https://mgi-link.genefoundry.org"]' in text
