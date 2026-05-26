"""Admin router tests — all endpoints require the admin API-key override."""
import pytest


# ── Auth guard ─────────────────────────────────────────────────────────────────

async def test_admin_requires_api_key(anon_client):
    """Requests without the X-API-Key header must be rejected."""
    r = await anon_client.get("/admin/teams")
    assert r.status_code == 403


# ── Teams ──────────────────────────────────────────────────────────────────────

async def test_create_team(admin_client):
    r = await admin_client.post("/admin/teams", json={"name": "Beta", "image": "http://img"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Beta"
    assert data["id"] is not None


async def test_list_teams(admin_client):
    await admin_client.post("/admin/teams", json={"name": "T1"})
    await admin_client.post("/admin/teams", json={"name": "T2"})
    r = await admin_client.get("/admin/teams")
    assert r.status_code == 200
    assert len(r.json()) == 2


async def test_get_team(admin_client):
    created = (await admin_client.post("/admin/teams", json={"name": "Solo"})).json()
    r = await admin_client.get(f"/admin/teams/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Solo"


async def test_get_team_not_found(admin_client):
    r = await admin_client.get("/admin/teams/9999")
    assert r.status_code == 404


async def test_update_team_image(admin_client):
    created = (await admin_client.post("/admin/teams", json={"name": "Img"})).json()
    r = await admin_client.patch(
        f"/admin/teams/{created['id']}", json={"image": "https://cdn.example.com/img.png"}
    )
    assert r.status_code == 200
    assert r.json()["image"] == "https://cdn.example.com/img.png"


async def test_delete_team(admin_client):
    created = (await admin_client.post("/admin/teams", json={"name": "Del"})).json()
    r = await admin_client.delete(f"/admin/teams/{created['id']}")
    assert r.status_code == 204
    assert (await admin_client.get(f"/admin/teams/{created['id']}")).status_code == 404


# ── Users ──────────────────────────────────────────────────────────────────────

async def test_create_user(admin_client):
    r = await admin_client.post("/admin/users", json={"username": "bob"})
    assert r.status_code == 201
    assert r.json()["username"] == "bob"
    assert r.json()["team_id"] is None


async def test_list_users(admin_client):
    await admin_client.post("/admin/users", json={"username": "u1"})
    await admin_client.post("/admin/users", json={"username": "u2"})
    r = await admin_client.get("/admin/users")
    assert r.status_code == 200
    assert len(r.json()) == 2


async def test_get_user_not_found(admin_client):
    assert (await admin_client.get("/admin/users/9999")).status_code == 404


async def test_assign_user_to_team(admin_client):
    team = (await admin_client.post("/admin/teams", json={"name": "Gamma"})).json()
    user = (await admin_client.post("/admin/users", json={"username": "carol"})).json()

    r = await admin_client.post(
        f"/admin/users/{user['id']}/team", json={"team_id": team["id"]}
    )
    assert r.status_code == 200
    assert r.json()["team_id"] == team["id"]


async def test_assign_user_to_missing_team(admin_client):
    user = (await admin_client.post("/admin/users", json={"username": "dave"})).json()
    r = await admin_client.post(f"/admin/users/{user['id']}/team", json={"team_id": 9999})
    assert r.status_code == 404


async def test_delete_user(admin_client):
    user = (await admin_client.post("/admin/users", json={"username": "eve"})).json()
    assert (await admin_client.delete(f"/admin/users/{user['id']}")).status_code == 204
    assert (await admin_client.get(f"/admin/users/{user['id']}")).status_code == 404


# ── Templates ──────────────────────────────────────────────────────────────────

async def test_create_template(admin_client):
    r = await admin_client.post(
        "/admin/templates",
        json={"title": "Hack 1", "repo_url": "https://github.com/org/repo"},
    )
    assert r.status_code == 201
    assert r.json()["training"] is False


async def test_update_template(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "Old", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    r = await admin_client.patch(f"/admin/templates/{tmpl['id']}", json={"title": "New"})
    assert r.status_code == 200
    assert r.json()["title"] == "New"


async def test_delete_template(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "Tmp", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    assert (await admin_client.delete(f"/admin/templates/{tmpl['id']}")).status_code == 204


# ── Questions ──────────────────────────────────────────────────────────────────

async def test_create_and_list_questions(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "T", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    tid = tmpl["id"]

    await admin_client.post(
        "/admin/questions", json={"template_id": tid, "points": 10, "body": "Q1"}
    )
    await admin_client.post(
        "/admin/questions", json={"template_id": tid, "points": 20, "body": "Q2"}
    )

    r = await admin_client.get(f"/admin/templates/{tid}/questions")
    assert r.status_code == 200
    assert len(r.json()) == 2
    assert {q["points"] for q in r.json()} == {10.0, 20.0}


async def test_update_question(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "T", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    q = (
        await admin_client.post(
            "/admin/questions",
            json={"template_id": tmpl["id"], "points": 5, "body": "Old body"},
        )
    ).json()

    r = await admin_client.patch(f"/admin/questions/{q['id']}", json={"points": 15})
    assert r.status_code == 200
    assert r.json()["points"] == 15.0


async def test_update_question_grading_prompt(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "T", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    q = (
        await admin_client.post(
            "/admin/questions",
            json={"template_id": tmpl["id"], "points": 5, "body": "Some Q"},
        )
    ).json()

    prompt = "Grade strictly. Output JSON {score, reasoning}."
    r = await admin_client.patch(
        f"/admin/questions/{q['id']}", json={"grading_prompt": prompt}
    )
    assert r.status_code == 200
    assert r.json()["grading_prompt"] == prompt


async def test_delete_question(admin_client):
    tmpl = (
        await admin_client.post(
            "/admin/templates",
            json={"title": "T", "repo_url": "https://github.com/org/r"},
        )
    ).json()
    q = (
        await admin_client.post(
            "/admin/questions",
            json={"template_id": tmpl["id"], "points": 5, "body": "Q"},
        )
    ).json()
    assert (await admin_client.delete(f"/admin/questions/{q['id']}")).status_code == 204


# ── Bonuses ────────────────────────────────────────────────────────────────────

async def test_create_bonus(admin_client):
    team = (await admin_client.post("/admin/teams", json={"name": "Bonus Team"})).json()
    r = await admin_client.post(
        "/admin/bonuses",
        json={
            "team_id": team["id"],
            "points": 5.0,
            "title": "First blood",
            "body": "Solved in under 10 min",
            "answer": "42",
        },
    )
    assert r.status_code == 201
    assert r.json()["points"] == 5.0


async def test_list_bonuses_by_team(admin_client):
    t1 = (await admin_client.post("/admin/teams", json={"name": "T1"})).json()
    t2 = (await admin_client.post("/admin/teams", json={"name": "T2"})).json()
    payload = {"points": 3.0, "title": "B", "body": "x", "answer": "y"}

    await admin_client.post("/admin/bonuses", json={"team_id": t1["id"], **payload})
    await admin_client.post("/admin/bonuses", json={"team_id": t1["id"], **payload})
    await admin_client.post("/admin/bonuses", json={"team_id": t2["id"], **payload})

    r = await admin_client.get(f"/admin/bonuses?team_id={t1['id']}")
    assert r.status_code == 200
    assert len(r.json()) == 2


async def test_update_bonus(admin_client):
    team = (await admin_client.post("/admin/teams", json={"name": "BT"})).json()
    bonus = (
        await admin_client.post(
            "/admin/bonuses",
            json={"team_id": team["id"], "points": 1.0, "title": "B", "body": "x", "answer": "y"},
        )
    ).json()
    r = await admin_client.patch(f"/admin/bonuses/{bonus['id']}", json={"points": 99.5})
    assert r.status_code == 200
    assert r.json()["points"] == 99.5


async def test_delete_bonus(admin_client):
    team = (await admin_client.post("/admin/teams", json={"name": "BT2"})).json()
    bonus = (
        await admin_client.post(
            "/admin/bonuses",
            json={"team_id": team["id"], "points": 1.0, "title": "B", "body": "x", "answer": "y"},
        )
    ).json()
    assert (await admin_client.delete(f"/admin/bonuses/{bonus['id']}")).status_code == 204


# ── HackathonInfo ──────────────────────────────────────────────────────────────

async def test_upsert_hackathon_info(admin_client):
    r = await admin_client.put(
        "/admin/hackathon",
        json={"timezone": "Europe/Paris", "score_max": 200.0},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["timezone"] == "Europe/Paris"
    assert data["score_max"] == 200.0


async def test_get_hackathon_info(admin_client):
    await admin_client.put("/admin/hackathon", json={"timezone": "UTC"})
    r = await admin_client.get("/admin/hackathon")
    assert r.status_code == 200
    assert r.json()["timezone"] == "UTC"


async def test_get_hackathon_info_not_configured(admin_client):
    r = await admin_client.get("/admin/hackathon")
    assert r.status_code == 404


async def test_upsert_is_idempotent(admin_client):
    await admin_client.put("/admin/hackathon", json={"timezone": "UTC", "score_max": 100.0})
    await admin_client.put("/admin/hackathon", json={"timezone": "US/Eastern"})
    r = await admin_client.get("/admin/hackathon")
    assert r.json()["timezone"] == "US/Eastern"
    assert r.json()["score_max"] == 100.0
