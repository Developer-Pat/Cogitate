"""The debug error routes — a static path must not be read as an id (comp 136).

`DELETE /errors/{error_id}` was declared before `DELETE /errors/resolved`, so the resolved-clear
route was unreachable: `ErrorTrackingService.clearResolved()` was answered by
`delete_error("resolved")`. Both handlers are stubs that return success, so the mistake was silent.
These pin WHICH handler answers — the wording is the only signal the two stubs give.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_delete_errors_resolved_reaches_the_clear_handler(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/debug/errors/resolved")

    assert response.status_code == 200
    assert response.json()["message"] == "Resolved errors deleted"


@pytest.mark.anyio
async def test_delete_errors_by_id_still_reaches_the_parameterised_handler(client: AsyncClient) -> None:
    response = await client.delete("/api/v1/debug/errors/abc123")

    assert response.status_code == 200
    assert response.json()["message"] == "Error abc123 deleted"
