"""Servidor FastAPI per al Test dels 4 Colors i el Panell de Professorat."""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import os
import secrets
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .questions import COLOR_ORDER, COLOR_PROFILES, QUESTIONS, ColorKey
from .scoring import build_results_from_sums, compute_results, generate_cooperative_groups
from .storage import Storage

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


def _load_dotenv(env_path: Path) -> None:
    """Carrega variables d'un fitxer .env local si existeix (sense sobreescriure l'entorn)."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv(BASE_DIR / ".env")


class VerifyCodeRequest(BaseModel):
    access_code: str = Field(..., min_length=1, max_length=64)


class SubmitTestRequest(BaseModel):
    access_code: str = Field(..., min_length=1, max_length=64)
    student_name: str = Field(..., min_length=2, max_length=120)
    class_group: str = Field(default="", max_length=60)
    answers: dict[str, int]


class TeacherLoginRequest(BaseModel):
    teacher_key: str = Field(..., min_length=1, max_length=128)


class TeacherConfigUpdate(BaseModel):
    access_code: str | None = Field(default=None, min_length=1, max_length=64)
    is_open: bool | None = None


class GenerateGroupsRequest(BaseModel):
    group_size: int = Field(default=4, ge=2, le=10)
    mode: str = Field(default="balanced")
    class_group: str = Field(default="", max_length=60)


class SaveGroupsRequest(BaseModel):
    class_group: str = Field(default="", max_length=60)
    groups: list[dict[str, Any]]


class ExportGroupsRequest(BaseModel):
    groups: list[dict[str, Any]]


class RestoreBackupRequest(BaseModel):
    content: str = Field(..., min_length=2)
    replace_existing: bool = False


class ImportCsvRequest(BaseModel):
    content: str = Field(..., min_length=2)
    class_group: str = Field(default="", max_length=60)
    replace_existing: bool = False


def _parse_color_name(raw_name: str) -> ColorKey:
    cleaned = raw_name.strip().casefold()
    for key in COLOR_ORDER:
        if cleaned == key or cleaned == COLOR_PROFILES[key].name.casefold():
            return key
    raise ValueError(f"Color desconegut al CSV: '{raw_name}'")


def _read_csv_rows(content: str) -> list[dict[str, str]]:
    text = content.lstrip("\ufeff").strip()
    if not text:
        raise ValueError("El fitxer CSV està buit.")
    sample = text.splitlines()[0]
    delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("El CSV no té capçaleres vàlides.")
    return list(reader)


def create_app(
    db_path: str | None = None,
    default_access_code: str | None = None,
    teacher_key: str | None = None,
    session_secret: str | None = None,
    database_url: str | None = None,
) -> FastAPI:
    storage = Storage(
        db_path=db_path,
        default_access_code=default_access_code,
        database_url=database_url,
    )
    resolved_teacher_key = (
        teacher_key if teacher_key is not None else os.environ.get("TEACHER_KEY", "profe1234")
    ).strip()
    resolved_secret = (
        session_secret
        if session_secret is not None
        else os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
    ).encode("utf-8")
    using_default_teacher_key = resolved_teacher_key == "profe1234"

    app = FastAPI(
        title="Els 4 Colors de la Meva Personalitat",
        description="Test de personalitat i generador de grups cooperatius per a tutoria",
        version="1.1.0",
    )
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    def _sign_token() -> str:
        sig = hmac.new(resolved_secret, b"teacher-authenticated", hashlib.sha256).hexdigest()
        return f"v1.{sig}"

    def _is_teacher_authenticated(request: Request) -> bool:
        cookie_val = request.cookies.get("teacher_session", "")
        expected = _sign_token()
        if cookie_val and hmac.compare_digest(cookie_val, expected):
            return True
        header_key = request.headers.get("X-Teacher-Key", "").strip()
        if header_key and hmac.compare_digest(header_key, resolved_teacher_key):
            return True
        return False

    def require_teacher(request: Request) -> None:
        if not _is_teacher_authenticated(request):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Cal iniciar sessió com a professorat.",
            )

    # --- Pàgines HTML ---
    @app.get("/", include_in_schema=False)
    def serve_student_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/professor", include_in_schema=False)
    def serve_teacher_page() -> FileResponse:
        return FileResponse(STATIC_DIR / "professor.html")

    @app.get("/health")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok", "backend": storage.backend}

    # --- API per a l'alumnat ---
    @app.post("/api/verify-code")
    def verify_code(payload: VerifyCodeRequest) -> dict[str, Any]:
        ok, message = storage.verify_access_code(payload.access_code)
        if not ok:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)
        return {
            "ok": True,
            "total_questions": len(QUESTIONS),
            "questions": [
                {
                    "id": q.id,
                    "number": q.number,
                    "text": q.text,
                    "hint": q.hint,
                }
                for q in QUESTIONS
            ],
        }

    @app.post("/api/submit")
    def submit_test(payload: SubmitTestRequest) -> dict[str, Any]:
        ok, message = storage.verify_access_code(payload.access_code)
        if not ok:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=message)

        student_name = payload.student_name.strip()
        if len(student_name) < 2:
            raise HTTPException(
                status_code=422,
                detail="Escriu el teu nom i cognoms (mínim 2 caràcters).",
            )

        try:
            results = compute_results(payload.answers)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        return storage.save_submission(
            student_name=student_name,
            class_group=payload.class_group,
            answers=payload.answers,
            results=results,
        )

    # --- API per al professorat ---
    @app.get("/api/teacher/status")
    def teacher_status(request: Request) -> dict[str, Any]:
        return {
            "authenticated": _is_teacher_authenticated(request),
            "using_default_key": using_default_teacher_key,
            "backend": storage.backend,
        }

    @app.post("/api/teacher/login")
    def teacher_login(payload: TeacherLoginRequest) -> JSONResponse:
        if not hmac.compare_digest(payload.teacher_key.strip(), resolved_teacher_key):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Clau de professorat incorrecta.",
            )
        response = JSONResponse({"ok": True})
        response.set_cookie(
            key="teacher_session",
            value=_sign_token(),
            httponly=True,
            samesite="lax",
            max_age=60 * 60 * 12,
        )
        return response

    @app.post("/api/teacher/logout")
    def teacher_logout() -> JSONResponse:
        response = JSONResponse({"ok": True})
        response.delete_cookie("teacher_session")
        return response

    @app.get("/api/teacher/config", dependencies=[Depends(require_teacher)])
    def get_teacher_config() -> dict[str, Any]:
        cfg = storage.get_session_config()
        cfg["using_default_key"] = using_default_teacher_key
        return cfg

    @app.put("/api/teacher/config", dependencies=[Depends(require_teacher)])
    def update_teacher_config(payload: TeacherConfigUpdate) -> dict[str, Any]:
        try:
            return storage.update_session_config(
                access_code=payload.access_code,
                is_open=payload.is_open,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.get("/api/teacher/submissions", dependencies=[Depends(require_teacher)])
    def list_submissions(class_group: str = "") -> dict[str, Any]:
        submissions = storage.list_submissions(class_group=class_group or None)
        color_counts = {c: 0 for c in COLOR_ORDER}
        for sub in submissions:
            color_counts[sub["predominant_color"]] += 1
        return {
            "total": len(submissions),
            "color_counts": color_counts,
            "class_groups": storage.list_class_groups(),
            "submissions": submissions,
        }

    @app.delete("/api/teacher/submissions/{submission_id}", dependencies=[Depends(require_teacher)])
    def delete_submission(submission_id: int) -> dict[str, bool]:
        deleted = storage.delete_submission(submission_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Registre no trobat.")
        return {"ok": True}

    @app.delete("/api/teacher/submissions", dependencies=[Depends(require_teacher)])
    def clear_submissions(class_group: str = "") -> dict[str, Any]:
        removed = storage.clear_submissions(class_group=class_group or None)
        storage.clear_saved_groups(class_group=class_group or None)
        return {"ok": True, "removed": removed}

    # --- Grups cooperatius persistents ---
    @app.get("/api/teacher/groups", dependencies=[Depends(require_teacher)])
    def get_saved_groups(class_group: str = "") -> dict[str, Any]:
        saved = storage.get_saved_groups(class_group=class_group or None)
        return {
            "total_groups": len(saved["groups"]),
            "updated_at": saved["updated_at"],
            "groups": saved["groups"],
        }

    @app.post("/api/teacher/groups", dependencies=[Depends(require_teacher)])
    def create_groups(payload: GenerateGroupsRequest) -> dict[str, Any]:
        submissions = storage.list_submissions(class_group=payload.class_group or None)
        try:
            groups = generate_cooperative_groups(
                students=submissions,
                group_size=payload.group_size,
                mode=payload.mode,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        saved = storage.save_groups(groups, class_group=payload.class_group or None)
        return {
            "total_students": len(submissions),
            "total_groups": len(groups),
            "mode": payload.mode,
            "updated_at": saved["updated_at"],
            "groups": groups,
        }

    @app.put("/api/teacher/groups", dependencies=[Depends(require_teacher)])
    def update_saved_groups(payload: SaveGroupsRequest) -> dict[str, Any]:
        saved = storage.save_groups(payload.groups, class_group=payload.class_group or None)
        return {
            "ok": True,
            "total_groups": len(saved["groups"]),
            "updated_at": saved["updated_at"],
            "groups": saved["groups"],
        }

    @app.delete("/api/teacher/groups", dependencies=[Depends(require_teacher)])
    def delete_saved_groups(class_group: str = "") -> dict[str, bool]:
        storage.clear_saved_groups(class_group=class_group or None)
        return {"ok": True}

    # --- Exportació i importació (CSV i JSON) ---
    @app.get("/api/teacher/export.csv", dependencies=[Depends(require_teacher)])
    def export_submissions_csv(class_group: str = "") -> StreamingResponse:
        submissions = storage.list_submissions(class_group=class_group or None)
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, delimiter=";")
        writer.writerow(
            [
                "ID",
                "Nom i cognoms",
                "Grup / Classe",
                "Color predominant",
                "Color secundari",
                "Vermell (punts)",
                "Vermell (% ocupació)",
                "Groc (punts)",
                "Groc (% ocupació)",
                "Verd (punts)",
                "Verd (% ocupació)",
                "Blau (punts)",
                "Blau (% ocupació)",
                "Total punts",
                "Data (UTC)",
            ]
        )
        for sub in submissions:
            by_color = {c["key"]: c for c in sub["colors"]}
            writer.writerow(
                [
                    sub["id"],
                    sub["student_name"],
                    sub["class_group"],
                    COLOR_PROFILES[sub["predominant_color"]].name,
                    COLOR_PROFILES[sub["secondary_color"]].name,
                    by_color["vermell"]["score"],
                    f"{by_color['vermell']['occupancy_pct']}%",
                    by_color["groc"]["score"],
                    f"{by_color['groc']['occupancy_pct']}%",
                    by_color["verd"]["score"],
                    f"{by_color['verd']['occupancy_pct']}%",
                    by_color["blau"]["score"],
                    f"{by_color['blau']['occupancy_pct']}%",
                    sub["total_score"],
                    sub["created_at"],
                ]
            )
        filename = f"resultats_4colors_{class_group or 'tots'}.csv".replace(" ", "_")
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/api/teacher/groups/export.csv", dependencies=[Depends(require_teacher)])
    def export_groups_csv(payload: ExportGroupsRequest) -> StreamingResponse:
        output = io.StringIO()
        output.write("\ufeff")
        writer = csv.writer(output, delimiter=";")
        writer.writerow(
            [
                "Equip",
                "Alumne/a",
                "Grup / Classe",
                "Color predominant",
                "Color secundari",
                "Vermell",
                "Groc",
                "Verd",
                "Blau",
            ]
        )
        for group in payload.groups:
            group_name = group.get("name", f"Equip {group.get('group_number', '')}")
            for member in group.get("members", []):
                sums = member.get("sums", {})
                p_name = COLOR_PROFILES.get(
                    member.get("predominant_color", "vermell"), COLOR_PROFILES["vermell"]
                ).name
                s_name = COLOR_PROFILES.get(
                    member.get("secondary_color", "groc"), COLOR_PROFILES["groc"]
                ).name
                writer.writerow(
                    [
                        group_name,
                        member.get("student_name", ""),
                        member.get("class_group", ""),
                        p_name,
                        s_name,
                        sums.get("vermell", ""),
                        sums.get("groc", ""),
                        sums.get("verd", ""),
                        sums.get("blau", ""),
                    ]
                )
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="grups_cooperatius.csv"'},
        )

    @app.get("/api/teacher/backup.json", dependencies=[Depends(require_teacher)])
    def download_backup_json() -> StreamingResponse:
        backup = storage.export_backup()
        content = json.dumps(backup, ensure_ascii=False, indent=2)
        return StreamingResponse(
            iter([content]),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="grups_cooperatius_copia.json"'},
        )

    @app.post("/api/teacher/restore.json", dependencies=[Depends(require_teacher)])
    def restore_backup_json(payload: RestoreBackupRequest) -> dict[str, Any]:
        try:
            data = json.loads(payload.content)
            summary = storage.restore_backup(data, replace_existing=payload.replace_existing)
        except (json.JSONDecodeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail=f"Còpia JSON no vàlida: {exc}") from exc
        return {"ok": True, **summary}

    @app.post("/api/teacher/import-csv", dependencies=[Depends(require_teacher)])
    def import_results_csv(payload: ImportCsvRequest) -> dict[str, Any]:
        try:
            rows = _read_csv_rows(payload.content)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        required_cols = {"Nom i cognoms", "Vermell (punts)", "Groc (punts)", "Verd (punts)", "Blau (punts)"}
        if not rows or not required_cols.issubset(set(rows[0].keys())):
            raise HTTPException(
                status_code=422,
                detail="El CSV no correspon al format exportat de resultats (resultats_4colors_*.csv).",
            )

        if payload.replace_existing:
            storage.clear_submissions(class_group=payload.class_group or None)

        imported = 0
        for row in rows:
            name = (row.get("Nom i cognoms") or "").strip()
            if not name:
                continue
            try:
                sums: dict[ColorKey, int] = {
                    "vermell": int(row["Vermell (punts)"]),
                    "groc": int(row["Groc (punts)"]),
                    "verd": int(row["Verd (punts)"]),
                    "blau": int(row["Blau (punts)"]),
                }
            except (ValueError, KeyError) as exc:
                raise HTTPException(
                    status_code=422, detail=f"Puntuació no vàlida per a '{name}': {exc}"
                ) from exc

            results = build_results_from_sums(sums=sums)
            group_val = (row.get("Grup / Classe") or payload.class_group or "").strip()
            created_at = (row.get("Data (UTC)") or "").strip() or None
            storage.save_submission(
                student_name=name,
                class_group=group_val,
                answers={},
                results=results,
                created_at=created_at,
            )
            imported += 1

        return {"ok": True, "imported": imported}

    @app.post("/api/teacher/import-groups-csv", dependencies=[Depends(require_teacher)])
    def import_groups_csv(payload: ImportCsvRequest) -> dict[str, Any]:
        try:
            rows = _read_csv_rows(payload.content)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        required_cols = {"Equip", "Alumne/a", "Color predominant"}
        if not rows or not required_cols.issubset(set(rows[0].keys())):
            raise HTTPException(
                status_code=422,
                detail="El CSV no correspon al format exportat d'equips (grups_cooperatius.csv).",
            )

        existing_by_key = {
            (s["student_name"].strip().casefold(), s["class_group"].strip().casefold()): s
            for s in storage.list_submissions(class_group=payload.class_group or None)
        }

        groups_by_name: dict[str, list[dict[str, Any]]] = {}
        group_order: list[str] = []

        for row in rows:
            eq_name = (row.get("Equip") or "").strip()
            st_name = (row.get("Alumne/a") or "").strip()
            if not eq_name or not st_name:
                continue
            cls_group = (row.get("Grup / Classe") or payload.class_group or "").strip()
            matched = existing_by_key.get((st_name.casefold(), cls_group.casefold()))

            if matched:
                member = {
                    "id": matched["id"],
                    "student_name": matched["student_name"],
                    "class_group": matched["class_group"],
                    "predominant_color": matched["predominant_color"],
                    "secondary_color": matched["secondary_color"],
                    "sums": matched["sums"],
                }
            else:
                try:
                    p_color = _parse_color_name(row.get("Color predominant") or "vermell")
                    s_color = _parse_color_name(row.get("Color secundari") or "groc")
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail=str(exc)) from exc
                sums = {
                    "vermell": int(row["Vermell"]) if (row.get("Vermell") or "").isdigit() else 0,
                    "groc": int(row["Groc"]) if (row.get("Groc") or "").isdigit() else 0,
                    "verd": int(row["Verd"]) if (row.get("Verd") or "").isdigit() else 0,
                    "blau": int(row["Blau"]) if (row.get("Blau") or "").isdigit() else 0,
                }
                member = {
                    "id": None,
                    "student_name": st_name,
                    "class_group": cls_group,
                    "predominant_color": p_color,
                    "secondary_color": s_color,
                    "sums": sums,
                }

            if eq_name not in groups_by_name:
                groups_by_name[eq_name] = []
                group_order.append(eq_name)
            groups_by_name[eq_name].append(member)

        formatted_groups: list[dict[str, Any]] = []
        for idx, eq_name in enumerate(group_order, start=1):
            members = groups_by_name[eq_name]
            counts = {c: 0 for c in COLOR_ORDER}
            for m in members:
                counts[m["predominant_color"]] += 1
            formatted_groups.append(
                {
                    "group_number": idx,
                    "name": eq_name,
                    "size": len(members),
                    "distinct_colors": sum(1 for c in COLOR_ORDER if counts[c] > 0),
                    "color_counts": counts,
                    "members": members,
                }
            )

        saved = storage.save_groups(formatted_groups, class_group=payload.class_group or None)
        return {
            "ok": True,
            "total_groups": len(formatted_groups),
            "updated_at": saved["updated_at"],
            "groups": formatted_groups,
        }

    return app


app = create_app()
