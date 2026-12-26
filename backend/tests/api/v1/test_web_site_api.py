"""The untracked project design site — `/api/v1/web` reads a `web/` root with the wiki's reader.

The live `web/` directory is gitignored working content (never in the repo), so the
test builds a tiny tree of its own and points the router's WEB_ROOT at it. What is
being pinned is the contract the viewer relies on: the index tree, a project page
answering under its directory URL (`/web/projects/News-Desk` -> `index.md`), the
sibling list, and the containment guard.
"""

from pathlib import Path

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.anyio


def _site(tmp_path: Path) -> Path:
    root = tmp_path / "web"
    desk = root / "projects" / "News-Desk"
    desk.mkdir(parents=True)
    (desk / "index.md").write_text(
        "---\ntitle: News Desk\ntags: project\n---\n"
        "# News Desk\n\nSee [[projects/News-Desk/Coverage]].\n",
        encoding="utf-8",
    )
    (desk / "Coverage.md").write_text("# Coverage\n\nbody\n", encoding="utf-8")
    return root


@pytest.fixture()
def web_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    import app.api.v1.web.router as web_router

    root = _site(tmp_path)
    monkeypatch.setattr(web_router, "WEB_ROOT", root)
    return root


async def test_index_tree_lists_the_projects(client: AsyncClient, web_root: Path) -> None:
    response = await client.get("/api/v1/web")
    assert response.status_code == 200, response.text
    tree = response.json()["tree"]
    assert [node["path"] for node in tree] == ["projects"]
    desk = tree[0]["children"][0]
    assert desk["path"] == "projects/News-Desk"
    titles = {child["path"]: child["name"] for child in desk["children"]}
    assert titles["projects/News-Desk/index"] == "News Desk"


async def test_project_answers_under_its_directory_url(client: AsyncClient, web_root: Path) -> None:
    response = await client.get("/api/v1/web/projects/News-Desk")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "News Desk"
    assert body["path"] == "projects/News-Desk"
    assert body["frontmatter"]["tags"] == "project"
    assert "See [[projects/News-Desk/Coverage]]." in body["content"]
    assert {child["path"] for child in body["children"]} == {"projects/News-Desk/Coverage"}


async def test_a_sibling_page_resolves(client: AsyncClient, web_root: Path) -> None:
    response = await client.get("/api/v1/web/projects/News-Desk/Coverage")
    assert response.status_code == 200, response.text
    assert response.json()["title"] == "Coverage"


async def test_missing_page_is_404(client: AsyncClient, web_root: Path) -> None:
    response = await client.get("/api/v1/web/projects/News-Desk/Nope")
    assert response.status_code == 404


async def test_an_absent_web_directory_is_an_empty_site(
    client: AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.v1.web.router as web_router

    monkeypatch.setattr(web_router, "WEB_ROOT", tmp_path / "no-web-here")
    response = await client.get("/api/v1/web")
    assert response.status_code == 200
    assert response.json()["tree"] == []


async def test_traversal_is_refused(client: AsyncClient, web_root: Path) -> None:
    response = await client.get("/api/v1/web/..%2F..%2Fetc%2Fpasswd")
    assert response.status_code in (400, 404)
