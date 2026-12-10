"""Proves unitàries i d'integració per al test dels 4 colors i el panell del professorat."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.questions import QUESTIONS
from app.scoring import compute_results

# Valors exactes de l'exemple de l'Excel proporcionat per la docent
# (unificant les dues files duplicades de "PERSISTENT, CONSTANT, PACIENT, TOSSUT" que valien 4)
EXCEL_SAMPLE_ANSWERS: dict[str, int] = {
    "q01": 2,
    "q02": 2,
    "q03": 4,
    "q04": 4,
    "q05": 4,
    "q06": 3,
    "q07": 1,
    "q08": 4,
    "q09": 1,
    "q10": 4,
    "q11": 4,
    "q12": 3,
    "q13": 2,
    "q14": 3,
    "q15": 2,
    "q16": 4,
    "q17": 4,
    "q18": 3,
    "q19": 4,
    "q20": 2,
    "q21": 4,
    "q22": 4,
    "q23": 4,
    "q24": 4,
    "q25": 3,
    "q26": 1,
    "q27": 2,
    "q28": 4,
    "q29": 2,
    "q30": 3,
    "q31": 1,
    "q32": 4,
    "q33": 2,
    "q34": 2,
    "q35": 1,
    "q36": 1,
    "q37": 1,
    "q38": 4,
    "q39": 2,
    "q40": 2,
    "q41": 3,
    "q42": 4,
    "q43": 3,
    "q44": 3,
    "q45": 3,
    "q46": 4,
    "q47": 1,
    "q48": 2,
}


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test.db"
    app = create_app(
        db_path=str(db_file),
        default_access_code="CLASSE26",
        teacher_key="clau-secreta",
        session_secret="test-secret-1234",
    )
    return TestClient(app)


def test_questions_structure() -> None:
    assert len(QUESTIONS) == 48
    counts = {"vermell": 0, "groc": 0, "verd": 0, "blau": 0}
    for q in QUESTIONS:
        for c in q.colors:
            counts[c] += 1
    assert counts == {"vermell": 14, "groc": 14, "verd": 14, "blau": 14}


def test_excel_parity_exact_calculations() -> None:
    res = compute_results(EXCEL_SAMPLE_ANSWERS)
    assert res["sums"] == {"vermell": 35, "groc": 37, "verd": 45, "blau": 40}
    assert res["total_score"] == 157
    assert res["predominant_color"] == "verd"
    assert res["secondary_color"] == "blau"

    by_color = {c["key"]: c for c in res["colors"]}
    assert by_color["vermell"]["occupancy"] == pytest.approx(0.625, abs=1e-5)
    assert by_color["groc"]["occupancy"] == pytest.approx(37 / 56, abs=1e-5)
    assert by_color["verd"]["occupancy"] == pytest.approx(45 / 56, abs=1e-5)
    assert by_color["blau"]["occupancy"] == pytest.approx(40 / 56, abs=1e-5)

    assert by_color["vermell"]["share"] == pytest.approx(35 / 157, abs=1e-5)
    assert by_color["groc"]["share"] == pytest.approx(37 / 157, abs=1e-5)
    assert by_color["verd"]["share"] == pytest.approx(45 / 157, abs=1e-5)
    assert by_color["blau"]["share"] == pytest.approx(40 / 157, abs=1e-5)


def test_student_flow_and_validation(client: TestClient) -> None:
    # Codi incorrecte rebutjat
    bad = client.post("/api/verify-code", json={"access_code": "ERRONI"})
    assert bad.status_code == 403

    # Codi correcte (case-insensitive)
    ok = client.post("/api/verify-code", json={"access_code": "classe26"})
    assert ok.status_code == 200
    assert ok.json()["total_questions"] == 48

    # Resposta fora de rang (0) rebutjada
    invalid_answers = dict(EXCEL_SAMPLE_ANSWERS, q01=0)
    bad_sub = client.post(
        "/api/submit",
        json={
            "access_code": "CLASSE26",
            "student_name": "Marc Valls",
            "class_group": "3r ESO A",
            "answers": invalid_answers,
        },
    )
    assert bad_sub.status_code == 422

    # Enviament correcte
    sub = client.post(
        "/api/submit",
        json={
            "access_code": "CLASSE26",
            "student_name": "Laia Puig",
            "class_group": "3r ESO A",
            "answers": EXCEL_SAMPLE_ANSWERS,
        },
    )
    assert sub.status_code == 200
    data = sub.json()
    assert data["predominant_color"] == "verd"
    assert data["sums"]["verd"] == 45


def test_teacher_dashboard_and_cooperative_groups(client: TestClient) -> None:
    # Sense login no es pot accedir
    assert client.get("/api/teacher/submissions").status_code == 401

    # Login erroni
    assert client.post("/api/teacher/login", json={"teacher_key": "malament"}).status_code == 401

    # Login correcte
    assert client.post("/api/teacher/login", json={"teacher_key": "clau-secreta"}).status_code == 200

    # Creem 8 alumnes amb perfils diferents (2 de cada color)
    color_profiles = {
        "vermell": {"q05": 4, "q06": 4, "q07": 4, "q16": 4, "q17": 4, "q26": 4, "q30": 4},
        "groc": {"q08": 4, "q09": 4, "q21": 4, "q22": 4, "q28": 4, "q31": 4, "q39": 4},
        "verd": {"q10": 4, "q11": 4, "q23": 4, "q29": 4, "q33": 4, "q38": 4, "q46": 4},
        "blau": {"q03": 4, "q04": 4, "q12": 4, "q13": 4, "q14": 4, "q24": 4, "q25": 4},
    }
    idx = 1
    for color, boosts in color_profiles.items():
        for copy in range(2):
            answers = {q.id: 1 for q in QUESTIONS}
            answers.update(boosts)
            res = client.post(
                "/api/submit",
                json={
                    "access_code": "CLASSE26",
                    "student_name": f"Alumne {color} {copy + 1}",
                    "class_group": "4t ESO B",
                    "answers": answers,
                },
            )
            assert res.status_code == 200
            assert res.json()["predominant_color"] == color
            idx += 1

    # Comprovem el llistat del professorat
    listing = client.get("/api/teacher/submissions").json()
    assert listing["total"] == 8
    assert listing["color_counts"] == {"vermell": 2, "groc": 2, "verd": 2, "blau": 2}

    # Generem 2 grups equilibrats de 4 persones: cada grup ha de tenir els 4 colors!
    groups_res = client.post(
        "/api/teacher/groups",
        json={"group_size": 4, "mode": "balanced", "class_group": "4t ESO B"},
    )
    assert groups_res.status_code == 200
    groups = groups_res.json()["groups"]
    assert len(groups) == 2
    for g in groups:
        assert g["size"] == 4
        assert g["distinct_colors"] == 4

    # Canviem el codi d'accés i comprovem que l'antic deixa de funcionar
    cfg = client.put("/api/teacher/config", json={"access_code": "NOUCODI", "is_open": True})
    assert cfg.status_code == 200
    assert client.post("/api/verify-code", json={"access_code": "CLASSE26"}).status_code == 403
    assert client.post("/api/verify-code", json={"access_code": "NOUCODI"}).status_code == 200

    # Exportació CSV
    csv_res = client.get("/api/teacher/export.csv")
    assert csv_res.status_code == 200
    assert "Alumne vermell 1" in csv_res.text

    # Els grups generats s'han desat automàticament a la BD
    saved_groups = client.get("/api/teacher/groups", params={"class_group": "4t ESO B"})
    assert saved_groups.status_code == 200
    assert saved_groups.json()["total_groups"] == 2

    # Moure un alumne manualment amb PUT /api/teacher/groups i recuperar-ho
    edited_groups = saved_groups.json()["groups"]
    moved_member = edited_groups[0]["members"].pop()
    edited_groups[1]["members"].append(moved_member)
    put_res = client.put(
        "/api/teacher/groups",
        json={"class_group": "4t ESO B", "groups": edited_groups},
    )
    assert put_res.status_code == 200
    reloaded = client.get("/api/teacher/groups", params={"class_group": "4t ESO B"}).json()
    assert len(reloaded["groups"][0]["members"]) == 3
    assert len(reloaded["groups"][1]["members"]) == 5

    # Exportació d'equips CSV
    groups_csv = client.post("/api/teacher/groups/export.csv", json={"groups": reloaded["groups"]})
    assert groups_csv.status_code == 200
    assert "Equip 1" in groups_csv.text


def test_backup_restore_and_csv_import(tmp_path: Path) -> None:
    app1 = create_app(
        db_path=str(tmp_path / "db1.db"),
        default_access_code="CLASSE26",
        teacher_key="clau",
        session_secret="sec",
    )
    c1 = TestClient(app1)
    assert c1.post("/api/teacher/login", json={"teacher_key": "clau"}).status_code == 200
    c1.post(
        "/api/submit",
        json={
            "access_code": "CLASSE26",
            "student_name": "Laia Puig",
            "class_group": "3r A",
            "answers": EXCEL_SAMPLE_ANSWERS,
        },
    )
    c1.post(
        "/api/submit",
        json={
            "access_code": "CLASSE26",
            "student_name": "Oriol Martí",
            "class_group": "3r A",
            "answers": {q.id: 2 for q in QUESTIONS},
        },
    )
    c1.post("/api/teacher/groups", json={"group_size": 2, "mode": "balanced", "class_group": "3r A"})

    # 1. Còpia JSON completa i restauració en una BD nova
    backup_json = c1.get("/api/teacher/backup.json").text
    exported_csv = c1.get("/api/teacher/export.csv").text
    saved = c1.get("/api/teacher/groups", params={"class_group": "3r A"}).json()["groups"]
    exported_groups_csv = c1.post("/api/teacher/groups/export.csv", json={"groups": saved}).text

    app2 = create_app(
        db_path=str(tmp_path / "db2.db"),
        default_access_code="ALTRA",
        teacher_key="clau",
        session_secret="sec",
    )
    c2 = TestClient(app2)
    assert c2.post("/api/teacher/login", json={"teacher_key": "clau"}).status_code == 200

    res_restore = c2.post(
        "/api/teacher/restore.json",
        json={"content": backup_json, "replace_existing": True},
    )
    assert res_restore.status_code == 200
    assert res_restore.json()["imported_submissions"] == 2
    assert res_restore.json()["restored_group_sets"] == 1
    assert c2.get("/api/teacher/submissions").json()["total"] == 2
    assert c2.get("/api/teacher/groups", params={"class_group": "3r A"}).json()["total_groups"] == 1

    # 2. Importació des dels CSV exportats en una tercera BD buida
    app3 = create_app(
        db_path=str(tmp_path / "db3.db"),
        default_access_code="CLASSE26",
        teacher_key="clau",
        session_secret="sec",
    )
    c3 = TestClient(app3)
    assert c3.post("/api/teacher/login", json={"teacher_key": "clau"}).status_code == 200
    imp_res = c3.post(
        "/api/teacher/import-csv",
        json={"content": exported_csv, "class_group": "", "replace_existing": False},
    )
    assert imp_res.status_code == 200
    assert imp_res.json()["imported"] == 2

    imp_grp = c3.post(
        "/api/teacher/import-groups-csv",
        json={"content": exported_groups_csv, "class_group": "3r A"},
    )
    assert imp_grp.status_code == 200
    assert imp_grp.json()["total_groups"] == 1
    assert c3.get("/api/teacher/groups", params={"class_group": "3r A"}).json()["total_groups"] == 1

