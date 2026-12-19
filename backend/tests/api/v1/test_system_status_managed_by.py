"""`/system/status` says who owns the process — the systemd unit or the launcher.

The Dashboard's Stop copy names the command that starts the app again: under
`cogitate.service` it is `sudo systemctl start cogitate`; under the dev launcher
it is `./cogitate.sh start`. The backend answers which from systemd's own marker
(`INVOCATION_ID`, set for every service process it starts) — never from a guess
about the tree or the ports.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


class TestManagedBy:
    async def test_launcher_when_no_systemd_marker(
        self, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.delenv("INVOCATION_ID", raising=False)
        response = await client.get("/api/v1/system/status")
        assert response.status_code == 200
        assert response.json()["managed_by"] == "launcher"

    async def test_systemd_when_the_unit_started_us(
        self, client: AsyncClient, monkeypatch: pytest.MonkeyPatch
    ):
        monkeypatch.setenv("INVOCATION_ID", "3f7d2a1e9c4b4d8a8f0e1b2c3d4e5f60")
        response = await client.get("/api/v1/system/status")
        assert response.status_code == 200
        assert response.json()["managed_by"] == "systemd"
