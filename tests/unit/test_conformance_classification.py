"""Classification guards for opt-in live conformance probes."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.conformance.test_transport_v1 import test_mcp_transport_standard_v1


def test_mcp_transport_probe_is_opt_in_and_bypasses_unit_network_deny() -> None:
    """The vendored probe stays skipped without CONFORMANCE_MCP_URL and lives under
    ``tests/conformance/`` so ``deny_network_for_unit_tests`` exempts it."""
    markers = getattr(test_mcp_transport_standard_v1, "pytestmark", [])
    assert any(marker.name == "skipif" for marker in markers)
    conftest_text = (Path(__file__).resolve().parents[1] / "conftest.py").read_text(
        encoding="utf-8"
    )
    assert '"tests/conformance"' in conftest_text


def test_unit_socket_connection_is_blocked() -> None:
    """The default unit-test suite must retain its outbound-network boundary."""
    import socket

    with pytest.raises(AssertionError, match="unit tests must mock outbound network access"):
        socket.create_connection(("127.0.0.1", 9))
