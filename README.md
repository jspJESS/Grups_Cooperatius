# Els 4 Colors de la Meva Personalitat — Grups Cooperatius

Aplicació web en **Python (FastAPI + SQLite)** i **100% en català** per passar el test dels 4 colors a les sessions de tutoria, mostrar a l'alumnat les seves estadístiques i formar grups cooperatius equilibrats des del Panell del Professorat.

## Funcionalitats principals

- **Accés protegit amb codi de sessió**: l'alumnat introdueix nom, grup (opcional) i el codi que li dius el dia de la tutoria (també pots compartir un enllaç directe `/?codi=ELTEUCODI`).
- **Qüestionari guiat de 48 ítems (escala 1 a 4)**: una pregunta cada vegada, barra de progrés, dreceres de teclat (`1`–`4`) i desat automàtic d'esborrany al navegador.
- **Pàgina de resultats per a l'alumne/a**:
  - Color predominant i 2n color, amb descripció i rol dins d'un equip cooperatiu.
  - Gràfic de barres i gràfic radar dels 4 colors (**Vermell**, **Groc**, **Verd**, **Blau**).
  - Taula amb suma de valors, % de distribució i % d'ocupació (mateixes fórmules que l'Excel original).
  - Desglossament interactiu dels 14 trets de cada color.
- **Panell del Professorat (`/professor`)**:
  - Canviar en directe el codi d'accés i obrir o tancar el test.
  - Veure les respostes i estadístiques de la classe en temps real.
  - **Generador automàtic de grups cooperatius** (equilibrats per colors o homogenis), amb possibilitat de moure alumnes d'equip manualment, imprimir o exportar a CSV.
  - Exportació completa de resultats a **CSV compatible amb Excel**.

---

## Execució en local

### Opció 1: Amb `uv` (recomanat)
```bash
uv sync
uv run uvicorn app.main:app --reload
```

### Opció 2: Amb `pip` i Python 3.11+
```bash
python -m venv .venv
# A Windows PowerShell:
.venv\Scripts\Activate.ps1
# A Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Obre al navegador:
- Alumnat: `http://127.0.0.1:8000`
- Professorat: `http://127.0.0.1:8000/professor`

---

## Configuració i seguretat (Repositori públic)

Per no exposar cap contrasenya dins del repositori públic de GitHub, configura les variables d'entorn (en local copiant `.env.example` a `.env`, i en producció al panell del servei on la despleguis):

| Variable | Descripció | Valor d'exemple |
|---|---|---|
| `ACCESS_CODE` | Codi inicial per als alumnes (es pot canviar després al panell `/professor`) | `TUTORIA2026` |
| `TEACHER_KEY` | Contrasenya per accedir a `/professor` | `clau-segura-tutoria` |
| `DATABASE_URL` | *(Recomanat en producció)* URL de PostgreSQL (p. ex. Neon o Supabase) perquè no s'esborri res | `postgresql://usuari:pass@host/bd?sslmode=require` |
| `SESSION_SECRET` | Cadena aleatòria per signar la sessió del professorat | *(cadena llarga aleatòria)* |
| `DATABASE_PATH` | Ruta del fitxer SQLite local (si no hi ha `DATABASE_URL`) | `data/grups_cooperatius.db` |

---

## Desplegament gratuït recomanat (per exemple a Render)

Com que GitHub Pages només serveix HTML estàtic i aquesta web té servidor Python + base de dades, la pots desplegar gratuïtament connectant aquest repositori a **Render** (o Railway / PythonAnywhere):

1. Crea un compte gratuït a [Render](https://render.com) i connecta el teu repositori `jspJESS/Grups_Cooperatius`.
2. Tria **New → Web Service** (entorn **Python 3**):
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. A **Environment Variables**, afegeix `TEACHER_KEY`, `ACCESS_CODE` i `SESSION_SECRET`.
4. En menys de 2 minuts tindràs una URL pública tipus `https://grups-cooperatius.onrender.com` llesta per fer servir a tutoria!

> **Nota sobre plans gratuïts**: Al pla gratuït de Render, el disc local s'reinicia quan es torna a desplegar o s'atura el servei passats uns minuts d'inactivitat. Per a una sessió de tutoria d'una hora funciona perfectament, i en acabar et recomanem clicar **Exportar CSV** per desar-te els resultats i els grups al teu ordinador.

---

## Tests

```bash
uv run pytest
```
