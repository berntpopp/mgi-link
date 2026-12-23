"""Regressions: failed-build recovery, ambiguous orthologs, event-loop offload."""

from __future__ import annotations

import shutil
import sqlite3
import threading
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from mgi_link import app as app_module
from mgi_link import immutable_data
from mgi_link.config import REPORT_FILENAMES, MgiDataConfig
from mgi_link.data.repository import MgiRepository
from mgi_link.exceptions import AmbiguousQueryError, DataUnavailableError
from mgi_link.ingest import builder, downloader
from mgi_link.services.mgi_service import MgiService
from tests.conftest import FIXTURES_DIR


def _mock_reports(config: MgiDataConfig, version: str) -> None:
    for key, filename in REPORT_FILENAMES.items():
        body = (FIXTURES_DIR / filename).read_bytes()

        def reply(request: httpx.Request, body: bytes = body) -> httpx.Response:
            if request.headers.get("If-None-Match") == version:
                return httpx.Response(304)
            return httpx.Response(200, content=body, headers={"ETag": version})

        respx.get(config.report_url(key)).mock(side_effect=reply)


@respx.mock
def test_failed_build_is_retried_on_the_next_refresh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = MgiDataConfig(data_dir=tmp_path, db_filename="mgi.sqlite")
    _mock_reports(config, '"v1"')
    assert builder.rebuild(config, force=False).changed is True
    assert builder.rebuild(config, force=False).changed is False

    _mock_reports(config, '"v2"')
    with monkeypatch.context() as patch:

        def broken(*_args: Any, **_kwargs: Any) -> Any:
            raise RuntimeError("build failed after the download")

        patch.setattr(builder, "_build_from_download", broken)
        with pytest.raises(RuntimeError):
            builder.rebuild(config, force=False)

    # Upstream now answers 304 for every report, yet the index still holds v1.
    result = builder.rebuild(config, force=False)
    assert result.changed is True
    assert '"v2"' in result.meta.source_validators.replace("\\", "")
    assert builder.rebuild(config, force=False).changed is False


@respx.mock
def test_missing_local_report_is_downloaded_unconditionally(tmp_path: Path) -> None:
    config = MgiDataConfig(data_dir=tmp_path, db_filename="mgi.sqlite")
    _mock_reports(config, '"v1"')
    first = downloader.download_file(config, "disease")
    assert first.path is not None
    first.path.unlink()
    again = downloader.download_file(config, "disease")
    assert again.not_modified is False
    assert again.path is not None and again.path.exists()


def test_human_gene_with_several_mouse_orthologs_is_ambiguous(
    built_db: Path, tmp_path: Path
) -> None:
    db = tmp_path / "mgi.sqlite"
    shutil.copy(built_db, db)
    conn = sqlite3.connect(db)
    conn.executemany(
        "INSERT INTO xref (mgi_id, source, value, value_upper) VALUES (?, 'human_symbol', ?, ?)",
        [("MGI:98968", "AMY1A", "AMY1A"), ("MGI:97490", "AMY1A", "AMY1A")],
    )
    conn.commit()
    conn.close()
    repo = MgiRepository(db)
    try:
        with pytest.raises(AmbiguousQueryError) as excinfo:
            MgiService(repo).resolve("AMY1A")
    finally:
        repo.close()
    assert {c["mgi_id"] for c in excinfo.value.candidates} == {"MGI:98968", "MGI:97490"}


@pytest.mark.parametrize(
    ("tool", "args", "method"),
    [
        ("get_marker_alleles", {"query": "Wt1"}, "get_alleles"),
        ("get_marker_phenotypes", {"query": "Wt1"}, "get_phenotypes"),
        ("get_phenotype_overview", {"query": "Wt1"}, "get_phenotype_overview"),
        ("find_markers_by_phenotype", {"mp_id": "MP:0005367"}, "find_markers_by_phenotype"),
        ("get_marker_ortholog", {"query": "Wt1"}, "get_ortholog"),
        ("get_marker_diseases", {"query": "Wt1"}, "get_diseases"),
        ("get_mp_term", {"mp_id": "MP:0005367"}, "get_mp_term"),
        ("search_phenotype_terms", {"query": "renal"}, "search_phenotype_terms"),
        ("get_diagnostics", {}, "get_diagnostics"),
    ],
)
async def test_tool_queries_run_off_the_event_loop(
    facade: Any, monkeypatch: pytest.MonkeyPatch, tool: str, args: dict[str, Any], method: str
) -> None:
    threads: list[int] = []
    real = getattr(MgiService, method)

    def spy(self: MgiService, *a: Any, **kw: Any) -> Any:
        threads.append(threading.get_ident())
        return real(self, *a, **kw)

    monkeypatch.setattr(MgiService, method, spy)
    await facade.call_tool(tool, args)
    assert threads and threading.get_ident() not in threads


async def test_health_hashes_the_index_off_the_event_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    threads: list[int] = []

    def verify(*_args: Any) -> dict[str, str]:
        threads.append(threading.get_ident())
        raise DataUnavailableError("not a restored release")

    monkeypatch.setattr(immutable_data, "verify_runtime_identity", verify)
    transport = httpx.ASGITransport(app=app_module.create_app())
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
        assert (await client.get("/health")).json()["status"] == "ok"
    assert threads and threading.get_ident() not in threads
