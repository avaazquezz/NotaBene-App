"""
Branch 8 - Animals backend tests (>= 10 tests).
"""
from __future__ import annotations

import pytest
from httpx import AsyncClient

BASE = "/api"
ANIMALS = f"{BASE}/animals"
MATINGS = f"{BASE}/matings"
LITTERS = f"{BASE}/litters"
COHORTS = f"{BASE}/cohorts"


async def _register(client: AsyncClient, email: str = "alice@lab.be") -> tuple[dict, str]:
    r = await client.post(f"{BASE}/auth/register", json={
        "email": email, "password": "secret123", "name": "Alice", "role": "Chercheur"})
    data = r.json()
    token = data["access_token"]
    tr = await client.post(f"{BASE}/teams", json={"name": "Test Lab"},
                           headers={"Authorization": f"Bearer {token}"})
    if tr.status_code == 201:
        data["invite_code"] = tr.json().get("invite_code")
    return data, token


async def _create_animal(client: AsyncClient, token: str, **overrides) -> dict:
    payload = {"species": "Souris", "sex": "Male", "genotype": "C57BL/6",
               "lineage": "WT", "colony": "Colonie A", "cage": "C1",
               "tracking_status": "Disponible", "status": "Vivant", **overrides}
    r = await client.post(ANIMALS, json=payload, headers={"Authorization": f"Bearer {token}"})
    return r.json()


@pytest.mark.asyncio
async def test_animal_create_success(client: AsyncClient):
    _, token = await _register(client)
    r = await client.post(ANIMALS, json={"species": "Souris", "sex": "Femelle",
        "genotype": "BALB/c", "lineage": "WT", "colony": "Colonie B", "cage": "C2",
        "status": "Vivant", "tracking_status": "Disponible"},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    data = r.json()
    assert data["species"] == "Souris"
    assert data["sex"] == "Femelle"
    assert data["status"] == "Vivant"
    assert "id" in data
    assert len(data["history"]) == 1
    assert data["history"][0]["event"] == "created"


@pytest.mark.asyncio
async def test_animal_list_paginated(client: AsyncClient):
    _, token = await _register(client)
    await _create_animal(client, token, species="Souris")
    await _create_animal(client, token, species="Rat")
    r = await client.get(ANIMALS, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 2
    assert len(data["items"]) == 2


@pytest.mark.asyncio
async def test_animal_get_by_id(client: AsyncClient):
    _, token = await _register(client)
    created = await _create_animal(client, token)
    r = await client.get(f"{ANIMALS}/{created['id']}", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["species"] == created["species"]


@pytest.mark.asyncio
async def test_animal_update(client: AsyncClient):
    _, token = await _register(client)
    created = await _create_animal(client, token)
    r = await client.patch(f"{ANIMALS}/{created['id']}", json={"genotype": "C57BL/6J", "cage": "C3"},
                           headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["genotype"] == "C57BL/6J"


@pytest.mark.asyncio
async def test_animal_delete(client: AsyncClient):
    _, token = await _register(client)
    created = await _create_animal(client, token)
    r = await client.delete(f"{ANIMALS}/{created['id']}", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 204
    r2 = await client.get(f"{ANIMALS}/{created['id']}", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 404


@pytest.mark.asyncio
async def test_animal_search(client: AsyncClient):
    _, token = await _register(client)
    await _create_animal(client, token, species="Souris", genotype="C57BL/6")
    await _create_animal(client, token, species="Rat", genotype="Sprague-Dawley")
    r = await client.get(f"{ANIMALS}?search=Souris", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["species"] == "Souris"


@pytest.mark.asyncio
async def test_animal_filter_by_status(client: AsyncClient):
    _, token = await _register(client)
    await _create_animal(client, token, status="Vivant")
    await _create_animal(client, token, status="Euthanasie")
    r = await client.get(f"{ANIMALS}?status=Euthanasie", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["status"] == "Euthanasie"


@pytest.mark.asyncio
async def test_animal_filter_by_tracking(client: AsyncClient):
    _, token = await _register(client)
    await _create_animal(client, token, tracking_status="Disponible")
    await _create_animal(client, token, tracking_status="En experience")
    r = await client.get(f"{ANIMALS}?tracking_status=En experience",
                         headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["tracking_status"] == "En experience"


@pytest.mark.asyncio
async def test_animal_add_note(client: AsyncClient):
    _, token = await _register(client)
    created = await _create_animal(client, token)
    r = await client.post(f"{ANIMALS}/{created['id']}/notes",
                          json={"text": "Animal seems lethargic", "level": "warning"},
                          headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    data = r.json()
    assert len(data["team_notes"]) == 1
    assert data["team_notes"][0]["text"] == "Animal seems lethargic"
    assert data["team_notes"][0]["level"] == "warning"
    assert data["team_notes"][0]["status"] == "active"


@pytest.mark.asyncio
async def test_animal_resolve_note(client: AsyncClient):
    _, token = await _register(client)
    created = await _create_animal(client, token)
    r_add = await client.post(f"{ANIMALS}/{created['id']}/notes",
                              json={"text": "Check weight", "level": "info"},
                              headers={"Authorization": f"Bearer {token}"})
    note_time = r_add.json()["team_notes"][0]["time"]
    r = await client.post(f"{ANIMALS}/{created['id']}/notes/{note_time}/resolve",
                          headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["team_notes"][0]["status"] == "resolved"


@pytest.mark.asyncio
async def test_animal_auth_required(client: AsyncClient):
    r = await client.get(ANIMALS)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_animal_team_isolation(client: AsyncClient):
    _, token_a = await _register(client, "alice@lab.be")
    await _create_animal(client, token_a, species="Team A Mouse")
    _, token_b = await _register(client, "bob@lab.be")
    r = await client.get(ANIMALS, headers={"Authorization": f"Bearer {token_b}"})
    assert r.status_code == 200
    assert r.json()["total"] == 0


@pytest.mark.asyncio
async def test_mating_create_success(client: AsyncClient):
    _, token = await _register(client)
    r = await client.post(MATINGS, json={"male": "M-001", "female": "F-001",
        "cage": "M1", "start_date": "2025-06-15", "notes": "Test cross"},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    assert r.json()["male"] == "M-001"
    assert r.json()["status"] == "active"


@pytest.mark.asyncio
async def test_mating_list_and_update(client: AsyncClient):
    _, token = await _register(client)
    r_create = await client.post(MATINGS, json={"male": "M-002", "female": "F-002"},
                                 headers={"Authorization": f"Bearer {token}"})
    mating_id = r_create.json()["id"]
    r_list = await client.get(MATINGS, headers={"Authorization": f"Bearer {token}"})
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 1
    r_patch = await client.patch(f"{MATINGS}/{mating_id}", json={"status": "termine", "notes": "Done"},
                                 headers={"Authorization": f"Bearer {token}"})
    assert r_patch.status_code == 200
    assert r_patch.json()["status"] == "termine"


@pytest.mark.asyncio
async def test_litter_create_with_animals(client: AsyncClient):
    _, token = await _register(client)
    r = await client.post(LITTERS, json={"number": 1, "dob": "2025-06-15", "count": 3,
        "species": "Souris", "lineage": "C57BL/6", "colony": "Colonie A", "cage": "L1"},
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    data = r.json()
    assert data["count"] == 3
    assert len(data["animals"]) == 3
    for i, a in enumerate(data["animals"], 1):
        assert a["tmp_id"].startswith("L1-")
        assert a["species"] == "Souris"
        assert a["tracking_status"] == "Nouveau-ne"


@pytest.mark.asyncio
async def test_litter_get_with_animals(client: AsyncClient):
    _, token = await _register(client)
    r_create = await client.post(LITTERS, json={"number": 2, "count": 2, "species": "Rat"},
                                 headers={"Authorization": f"Bearer {token}"})
    litter_id = r_create.json()["id"]
    r = await client.get(f"{LITTERS}/{litter_id}", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["number"] == 2
    assert len(data["animals"]) == 2
    assert data["animals"][0]["species"] == "Rat"


@pytest.mark.asyncio
async def test_cohort_create_and_list(client: AsyncClient):
    _, token = await _register(client)
    r = await client.post(COHORTS, json={"name": "Cohort A", "project": "Project X",
        "type": "Experimental", "goal": "Test efficacy", "sex_criteria": "Male",
        "geno_criteria": "WT"}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    assert r.json()["name"] == "Cohort A"
    assert r.json()["status"] == "actif"
    r_list = await client.get(COHORTS, headers={"Authorization": f"Bearer {token}"})
    assert r_list.status_code == 200
    assert r_list.json()["total"] == 1


@pytest.mark.asyncio
async def test_cohort_add_remove_animals(client: AsyncClient):
    _, token = await _register(client)
    r_c = await client.post(COHORTS, json={"name": "Test Cohort"},
                            headers={"Authorization": f"Bearer {token}"})
    cohort_id = r_c.json()["id"]
    a1 = await _create_animal(client, token, species="Mouse A")
    a2 = await _create_animal(client, token, species="Mouse B")
    r_add = await client.post(f"{COHORTS}/{cohort_id}/animals",
                              json={"animal_ids": [a1["id"], a2["id"]]},
                              headers={"Authorization": f"Bearer {token}"})
    assert r_add.status_code == 201
    assert r_add.json()["animal_count"] == 2
    r_rem = await client.delete(f"{COHORTS}/{cohort_id}/animals/{a1['id']}",
                                headers={"Authorization": f"Bearer {token}"})
    assert r_rem.status_code == 204
    r_get = await client.get(f"{COHORTS}/{cohort_id}", headers={"Authorization": f"Bearer {token}"})
    assert r_get.json()["animal_count"] == 1


@pytest.mark.asyncio
async def test_animal_stats(client: AsyncClient):
    _, token = await _register(client)
    await _create_animal(client, token, status="Vivant", tracking_status="Disponible", species="Souris")
    await _create_animal(client, token, status="Vivant", tracking_status="En experience", species="Souris")
    await _create_animal(client, token, status="Euthanasie", tracking_status="Suivi termine", species="Rat")
    r = await client.get(f"{ANIMALS}/stats", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 3
    assert data["vivants"] == 2
    assert data["euthanasies"] == 1
    assert data["by_species"]["Souris"] == 2
    assert data["by_species"]["Rat"] == 1


@pytest.mark.asyncio
async def test_animal_import(client: AsyncClient):
    _, token = await _register(client)
    r = await client.post(f"{ANIMALS}/import",
        json=[{"species": "Souris", "sex": "Male", "status": "Vivant", "tracking_status": "Disponible"},
              {"species": "Rat", "sex": "Femelle", "status": "Vivant", "tracking_status": "Disponible"}],
        headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    assert r.json()["imported"] == 2
