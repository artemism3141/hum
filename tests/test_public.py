"""Public router tests — no authentication required."""
from app.models import Bonus, Submission, Team, Template, User
from app.models.enums import SubmissionStatus


async def test_leaderboard_empty(anon_client):
    """Leaderboard returns an empty list when no teams exist."""
    r = await anon_client.get("/public/leaderboard")
    assert r.status_code == 200
    assert r.json() == []


async def test_leaderboard_teams_no_submissions(anon_client, db_session):
    """Teams with no submissions appear with score 0."""
    db_session.add(Team(name="Idle"))
    await db_session.commit()

    r = await anon_client.get("/public/leaderboard")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["score"] == 0.0
    assert data[0]["best_submission"] == 0.0
    assert data[0]["bonus_total"] == 0.0


async def test_leaderboard_sorted_by_score(anon_client, db_session):
    """Teams are ordered highest score first."""
    t1 = Team(name="Low")
    t2 = Team(name="High")
    db_session.add(t1)
    db_session.add(t2)
    await db_session.commit()
    await db_session.refresh(t1)
    await db_session.refresh(t2)

    tmpl = Template(title="T", repo_url="http://r.com")
    db_session.add(tmpl)
    await db_session.commit()
    await db_session.refresh(tmpl)

    u1 = User(username="u1", team_id=t1.id)
    u2 = User(username="u2", team_id=t2.id)
    db_session.add(u1)
    db_session.add(u2)
    await db_session.commit()
    await db_session.refresh(u1)
    await db_session.refresh(u2)

    db_session.add(
        Submission(
            user_id=u1.id, team_id=t1.id, template_id=tmpl.id,
            agent_endpoint="http://a", status=SubmissionStatus.GRADED, grade=20.0,
        )
    )
    db_session.add(
        Submission(
            user_id=u2.id, team_id=t2.id, template_id=tmpl.id,
            agent_endpoint="http://b", status=SubmissionStatus.GRADED, grade=80.0,
        )
    )
    await db_session.commit()

    r = await anon_client.get("/public/leaderboard")
    assert r.status_code == 200
    data = r.json()
    assert data[0]["team_name"] == "High"
    assert data[1]["team_name"] == "Low"


async def test_leaderboard_best_submission_only(anon_client, db_session):
    """Only the highest-grade GRADED submission counts per team."""
    t = Team(name="Multi")
    db_session.add(t)
    await db_session.commit()
    await db_session.refresh(t)

    tmpl = Template(title="T", repo_url="http://r.com")
    db_session.add(tmpl)
    await db_session.commit()
    await db_session.refresh(tmpl)

    u = User(username="multi_user", team_id=t.id)
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)

    for grade in [30.0, 90.0, 50.0]:
        db_session.add(
            Submission(
                user_id=u.id, team_id=t.id, template_id=tmpl.id,
                agent_endpoint="http://a", status=SubmissionStatus.GRADED, grade=grade,
            )
        )
    # A non-graded submission should not contribute
    db_session.add(
        Submission(
            user_id=u.id, team_id=t.id, template_id=tmpl.id,
            agent_endpoint="http://a", status=SubmissionStatus.CANCELED, grade=999.0,
        )
    )
    await db_session.commit()

    r = await anon_client.get("/public/leaderboard")
    data = r.json()
    assert data[0]["best_submission"] == 90.0
    assert data[0]["score"] == 90.0


async def test_leaderboard_score_includes_bonuses(anon_client, db_session, graded_submission, team):
    """score = best_submission + sum(bonuses)."""
    db_session.add(Bonus(team_id=team.id, points=10.0, title="B1", body="x", answer="y"))
    db_session.add(Bonus(team_id=team.id, points=5.0, title="B2", body="x", answer="y"))
    await db_session.commit()

    r = await anon_client.get("/public/leaderboard")
    data = r.json()
    assert data[0]["team_name"] == "Alpha"
    assert data[0]["best_submission"] == 75.0
    assert data[0]["bonus_total"] == 15.0
    assert data[0]["score"] == 90.0


async def test_leaderboard_includes_image(anon_client, db_session, team):
    r = await anon_client.get("/public/leaderboard")
    data = r.json()
    assert data[0]["image"] == "https://example.com/alpha.png"


async def test_hackathon_info_not_configured(anon_client):
    r = await anon_client.get("/public/hackathon")
    assert r.status_code == 404


async def test_hackathon_info_returns_data(anon_client, admin_client):
    await admin_client.put(
        "/admin/hackathon",
        json={"timezone": "UTC", "score_max": 150.0},
    )
    r = await anon_client.get("/public/hackathon")
    assert r.status_code == 200
    data = r.json()
    assert data["timezone"] == "UTC"
    assert data["score_max"] == 150.0
