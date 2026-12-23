"""The stdio server terminates on SIGTERM/SIGINT instead of swallowing them."""

from __future__ import annotations

import asyncio
import signal
import sys
from collections.abc import Iterator

import pytest

import server


@pytest.fixture(autouse=True)
def _restore_signal_handlers() -> Iterator[None]:
    saved = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}
    yield
    for number, handler in saved.items():
        signal.signal(number, handler)


def test_stdio_leaves_termination_signals_at_their_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[object] = []

    async def start_stdio_server(self: object) -> None:
        seen.extend(signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM))

    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    monkeypatch.setattr(server.UnifiedServerManager, "start_stdio_server", start_stdio_server)
    monkeypatch.setattr(sys, "argv", ["server.py", "--transport", "stdio"])
    for name in ("transport", "host", "port", "log_level"):  # _run() writes these back
        monkeypatch.setattr(server.settings, name, getattr(server.settings, name))
    asyncio.run(server._run())
    assert seen == [signal.SIG_DFL, signal.SIG_DFL]
