"""Branch 6 — Experiments tests (20 tests)."""
from __future__ import annotations
import uuid
from unittest.mock import AsyncMock, MagicMock
import pytest, pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import create_access_token
from app.models.experiment import Experiment
from app.models.exp_note import ExpNote
from app.models.exp_step import ExpStep
from app.models.project import Project
from app.models.team import Team
from app.models.user import User
from app.main import app

async def _tu(db, e="t@lab.be", n="T") -> tuple[Team, User]:
    t = Team(name="TL", invite_code=f"T{uuid.uuid4().hex[:4].upper()}")
    db.add(t); await db.flush()
    u = User(email=e, name=n, hashed_password="x", team_id=t.id)
    db.add(u); await db.flush(); await db.commit()
    return t, u

async def _t2(db):
    t = Team(name="OL", invite_code=f"O{uuid.uuid4().hex[:4].upper()}")
    db.add(t); await db.flush()
    u = User(email="o@lab.be", name="O", hashed_password="x", team_id=t.id)
    db.add(u); await db.flush(); await db.commit()
    return t, u

async def _pr(db, t, u):
    p = Project(team_id=t, name="P", created_by=u)
    db.add(p); await db.flush(); await db.commit()
    return p

async def _ex(db, t, u, pid=None, title="E", status="En cours", exp_type="Western Blot"):
    e = Experiment(
        team_id=t, project_id=pid,
        project_name="P" if pid else None,
        title=title, type=exp_type, status=status,
        created_by=u, tags=["t"],
    )
    db.add(e); await db.flush(); await db.commit()
    return e

def _h(u):
    return {"Authorization": f"Bearer {create_access_token({'sub': str(u.id)})}"}

@pytest_asyncio.fixture(autouse=True)
async def _mm():
    m = MagicMock()
    m.ensure_bucket = AsyncMock()
    async def up(f, p):
        return {"minio_key": f"{p}/m.pdf", "filename": "t.pdf", "size": 1024, "content_type": "application/pdf"}
    m.upload = up
    m.get_presigned_url = AsyncMock(return_value="https://m.ex/p")
    m.delete = AsyncMock()
    app.state.minio = m
    yield


async def test_create_project(client, db):
    t, u = await _tu(db)
    r = await client.post("/api/projects", json={"name": "NP"}, headers=_h(u))
    assert r.status_code == 201
    assert r.json()["name"] == "NP"


async def test_list_projects(client, db):
    t, u = await _tu(db)
    await _pr(db, t.id, u.id)
    r = await client.get("/api/projects", headers=_h(u))
    assert len(r.json()["items"]) >= 1


async def test_project_team_isolation(client, db):
    ta, ua = await _tu(db)
    tb, ub = await _t2(db)
    await _pr(db, tb.id, ub.id)
    r = await client.get("/api/projects", headers=_h(ua))
    assert len(r.json()["items"]) == 0


async def test_delete_project_detaches(client, db):
    t, u = await _tu(db)
    p = await _pr(db, t.id, u.id)
    e = await _ex(db, t.id, u.id, pid=p.id)
    eid = e.id  # cache before expire_all() to avoid lazy-load outside greenlet
    await client.delete(f"/api/projects/{p.id}", headers=_h(u))
    db.expire_all()
    ex = (await db.execute(select(Experiment).where(Experiment.id == eid))).scalar_one()
    assert ex.project_id is None


async def test_update_project_propagates_name(client, db):
    t, u = await _tu(db)
    p = await _pr(db, t.id, u.id)
    e = await _ex(db, t.id, u.id, pid=p.id)
    eid = e.id  # cache before expire_all() to avoid lazy-load outside greenlet
    r = await client.patch(f"/api/projects/{p.id}", json={"name": "Renamed"}, headers=_h(u))
    assert r.json()["name"] == "Renamed"
    db.expire_all()
    ex = (await db.execute(select(Experiment).where(Experiment.id == eid))).scalar_one()
    assert ex.project_name == "Renamed"


async def test_create_experiment(client, db):
    t, u = await _tu(db)
    r = await client.post("/api/experiments", json={
        "title": "MyE", "type": "Western Blot",
        "steps": [{"description": "S1"}],
    }, headers=_h(u))
    d = r.json()
    assert d["title"] == "MyE"
    assert len(d["steps"]) == 1


async def test_list_experiments_filters(client, db):
    t, u = await _tu(db)
    p = await _pr(db, t.id, u.id)
    await _ex(db, t.id, u.id, title="WB")
    await _ex(db, t.id, u.id, pid=p.id, title="IF", status="Terminee")
    assert (await client.get("/api/experiments?search=WB", headers=_h(u))).json()["total"] == 1
    assert (await client.get("/api/experiments?status=Terminee", headers=_h(u))).json()["total"] == 1
    assert (await client.get(f"/api/experiments?project_id={p.id}", headers=_h(u))).json()["total"] == 1


async def test_experiment_team_isolation(client, db):
    ta, ua = await _tu(db)
    tb, ub = await _t2(db)
    await _ex(db, tb.id, ub.id)
    assert (await client.get("/api/experiments", headers=_h(ua))).json()["total"] == 0


async def test_get_experiment_full(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    db.add(ExpStep(exp_id=e.id, step_order=1, description="S1"))
    db.add(ExpNote(exp_id=e.id, author_id=u.id, author_name=u.name, text="N1", note_type="observation"))
    await db.commit()
    d = (await client.get(f"/api/experiments/{e.id}", headers=_h(u))).json()
    assert len(d["steps"]) == 1
    assert len(d["notes"]) == 1


async def test_update_experiment_tracks_history(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    d = (await client.patch(f"/api/experiments/{e.id}", json={"title": "U"}, headers=_h(u))).json()
    assert any("Titre" in h["event"] for h in d["history"])


async def test_delete_experiment(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    assert (await client.delete(f"/api/experiments/{e.id}", headers=_h(u))).status_code == 204


async def test_change_status(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id, status="Planifiee")
    r = await client.patch(f"/api/experiments/{e.id}/status", json={"status": "En cours"}, headers=_h(u))
    assert r.json()["status"] == "En cours"


async def test_add_step(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    assert (await client.post(f"/api/experiments/{e.id}/steps", json={"description": "NS"}, headers=_h(u))).status_code == 201


async def test_toggle_step(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    s = ExpStep(exp_id=e.id, step_order=1, description="S1")
    db.add(s); await db.commit()
    r = await client.patch(f"/api/experiments/{e.id}/steps/{s.id}/toggle", headers=_h(u))
    assert r.json()["completed"] is True


async def test_add_note(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    r = await client.post(f"/api/experiments/{e.id}/notes", json={"text": "H", "note_type": "observation"}, headers=_h(u))
    assert r.status_code == 201
    assert r.json()["text"] == "H"


async def test_list_notes_filtered(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    db.add(ExpNote(exp_id=e.id, author_id=u.id, author_name=u.name, text="O", note_type="observation"))
    db.add(ExpNote(exp_id=e.id, author_id=u.id, author_name=u.name, text="R", note_type="resultat"))
    await db.commit()
    assert len((await client.get(f"/api/experiments/{e.id}/notes?note_type=resultat", headers=_h(u))).json()) == 1


async def test_add_comment_with_mention(client, db):
    t, u = await _tu(db)
    u2 = User(email="c@lab.be", name="Col", hashed_password="x", team_id=t.id)
    db.add(u2); await db.commit()
    e = await _ex(db, t.id, u.id)
    r = await client.post(f"/api/experiments/{e.id}/comments", json={"text": "Hi @Col"}, headers=_h(u))
    assert r.status_code == 201
    assert "Hi @Col" in r.json()["text"]


async def test_bom_update(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    r = await client.put(f"/api/experiments/{e.id}/products", json={"products": [{"name": "Ab"}]}, headers=_h(u))
    assert len(r.json()["products_used"]) == 1


async def test_animals_used_update(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    r = await client.put(f"/api/experiments/{e.id}/animals", json={"animals": [{"animal_id": "M1"}]}, headers=_h(u))
    assert len(r.json()["animals_used"]) == 1


async def test_figures_update(client, db):
    t, u = await _tu(db)
    e = await _ex(db, t.id, u.id)
    r = await client.put(f"/api/experiments/{e.id}/figures", json={"figures": [{"title": "F1", "layout": "1x2", "images": [{"minio_key": "k", "label": "A"}]}]}, headers=_h(u))
    assert len(r.json()["figures"]) == 1
