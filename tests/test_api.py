"""API smoke tests for Vinyl Vault, using the Flask test client.

Run locally with:  pytest tests/ -v
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import app  # noqa: E402  (import initializes the SQLite test DB)


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["app"] == "Vinyl Vault"


def test_list_albums_seeded(client):
    res = client.get("/api/albums")
    assert res.status_code == 200
    albums = res.get_json()
    assert len(albums) >= 10
    assert {"title", "artist", "year", "genre", "rating"} <= set(albums[0])


def test_create_validation(client):
    # missing fields
    res = client.post("/api/albums", json={"title": "Only title"})
    assert res.status_code == 400
    # bad year
    res = client.post(
        "/api/albums", json={"title": "X", "artist": "Y", "year": 1700}
    )
    assert res.status_code == 400
    # bad rating
    res = client.post(
        "/api/albums",
        json={"title": "X", "artist": "Y", "year": 2000, "rating": 9},
    )
    assert res.status_code == 400


def test_full_crud_cycle(client):
    res = client.post(
        "/api/albums",
        json={
            "title": "Test Album",
            "artist": "CI Runner",
            "year": 2026,
            "genre": "Test",
            "rating": 3,
        },
    )
    assert res.status_code == 201
    album_id = res.get_json()["id"]

    res = client.put(f"/api/albums/{album_id}", json={"rating": 5})
    assert res.status_code == 200
    assert res.get_json()["rating"] == 5

    res = client.get(f"/api/albums/{album_id}")
    assert res.status_code == 200

    res = client.delete(f"/api/albums/{album_id}")
    assert res.status_code == 200
    assert res.get_json() == {"deleted": album_id}

    res = client.get(f"/api/albums/{album_id}")
    assert res.status_code == 404


def test_search_and_stats(client):
    res = client.get("/api/albums?q=miles")
    assert res.status_code == 200
    assert any("Miles Davis" == a["artist"] for a in res.get_json())

    res = client.get("/api/stats")
    assert res.status_code == 200
    stats = res.get_json()
    assert stats["total_albums"] > 0
    assert len(stats["by_decade"]) > 0
    assert len(stats["by_genre"]) > 0
