"""Definició de les 48 preguntes unificades del test dels 4 colors i descripcions dels perfils."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ColorKey = Literal["vermell", "groc", "verd", "blau"]

COLOR_ORDER: tuple[ColorKey, ...] = ("vermell", "groc", "verd", "blau")


@dataclass(frozen=True)
class ColorProfile:
    key: ColorKey
    name: str
    hex_color: str
    soft_bg: str
    border_color: str
    tagline: str
    description: str
    group_role: str
    strengths: tuple[str, ...]
    watch_out: str


COLOR_PROFILES: dict[ColorKey, ColorProfile] = {
    "vermell": ColorProfile(
        key="vermell",
        name="Vermell",
        hex_color="#E11D48",
        soft_bg="#FFF1F2",
        border_color="#FECDD3",
        tagline="Acció, iniciativa i orientació a resultats",
        description=(
            "Ets una persona decidida, directa i resolutiva. T'agrada prendre la iniciativa, "
            "superar reptes i avançar ràpidament cap als objectius."
        ),
        group_role="Impulsor/a i líder d'acció: ajuda l'equip a prendre decisions i a no encallar-se.",
        strengths=("Empenta i determinació", "Comunicació directa", "Orientació a solucions"),
        watch_out="Recorda escoltar tots els punts de vista i donar temps a les persones més reflexives.",
    ),
    "groc": ColorProfile(
        key="groc",
        name="Groc",
        hex_color="#D97706",
        soft_bg="#FEFCE8",
        border_color="#FDE68A",
        tagline="Creativitat, entusiasme i connexió social",
        description=(
            "Ets una persona expressiva, optimista i plena d'idees. Contagies energia al grup, "
            "gaudeixes treballant amb altres persones i aportes solucions originals."
        ),
        group_role="Dinamitzador/a i creatiu/va: genera idees noves i manté la motivació del grup.",
        strengths=("Creativitat i intuïció", "Optimisme contagiós", "Facilitat per connectar"),
        watch_out="Intenta concretar les idees en passos reals i controlar els temps per acabar les tasques.",
    ),
    "verd": ColorProfile(
        key="verd",
        name="Verd",
        hex_color="#16A34A",
        soft_bg="#F0FDF4",
        border_color="#BBF7D0",
        tagline="Empatia, cooperació i harmonia d'equip",
        description=(
            "Ets una persona pacient, propera i conciliadora. Saps escoltar sense jutjar, "
            "ajudes qui ho necessita i vetlles perquè tothom se senti còmode i inclòs."
        ),
        group_role="Cohesionador/a i mediador/a: cuida el clima d'equip i assegura que tothom hi participi.",
        strengths=("Escolta activa i empatia", "Constància i paciència", "Esperit cooperatiu"),
        watch_out="No tinguis por de defensar les teves pròpies idees o d'afrontar canvis necessaris.",
    ),
    "blau": ColorProfile(
        key="blau",
        name="Blau",
        hex_color="#2563EB",
        soft_bg="#EFF6FF",
        border_color="#BFDBFE",
        tagline="Anàlisi, rigor, ordre i precisió",
        description=(
            "Ets una persona reflexiva, observadora i metòdica. Analitzes bé la informació "
            "abans d'actuar, cuides els detalls i busques que la feina quedi ben feta."
        ),
        group_role="Estratega i controlador/a de qualitat: aporta estructura, planificació i rigor.",
        strengths=("Pensament analític", "Organització i mètode", "Atenció al detall"),
        watch_out="Evita quedar-te atrapat/da en el perfeccionisme; de vegades val més avançar i millorar després.",
    ),
}


@dataclass(frozen=True)
class Question:
    id: str
    number: int
    text: str
    hint: str | None
    colors: dict[ColorKey, str]  # color -> etiqueta curta del tret (com a les fulles de l'Excel)


QUESTIONS: tuple[Question, ...] = (
    Question("q01", 1, "INTROVERTIT", None, {"blau": "INTROVERTIT", "verd": "INTROVERTIT"}),
    Question("q02", 2, "EXTROVERTIT", None, {"vermell": "EXTROVERTIT", "groc": "EXTROVERTIT"}),
    Question("q03", 3, "CONCRET", None, {"blau": "CONCRET"}),
    Question("q04", 4, "REFLEXIU: ANALITZO PER PRENDRE DECISIONS", None, {"blau": "REFLEXIU"}),
    Question("q05", 5, "AUTÒNOM", None, {"vermell": "AUTÒNOM"}),
    Question("q06", 6, "GAUDEIXO FENT MOLTES ACTIVITATS I SOC RESOLUTIU. EFICAÇ.", None, {"vermell": "EFICAÇ"}),
    Question("q07", 7, "DOMINANT, AUTORITARI: VULL QUE LES COSES ES FACIN COM VEIG I DIC", None, {"vermell": "AUTORITARI"}),
    Question("q08", 8, "INTUITIU: VEIENT QUÈ PASSA, IMAGINO QUÈ PASSARÀ DESPRÉS", None, {"groc": "INTUITIU"}),
    Question("q09", 9, "DESORGANITZAT, CAÒTIC. DISTRET", None, {"groc": "CAÒTIC"}),
    Question("q10", 10, "SENSIBLE, SENSITIU", None, {"verd": "SENSIBLE"}),
    Question("q11", 11, "PERSISTENT, CONSTANT, PACIENT, TOSSUT", None, {"verd": "PACIENT"}),
    Question("q12", 12, "METÒDIC, ORDENAT", None, {"blau": "METÒDIC"}),
    Question("q13", 13, "OBSERVADOR", None, {"blau": "OBSERVADOR"}),
    Question("q14", 14, "PERFECCIONISTA i DETALLISTA", None, {"blau": "PERFECCIONISTA"}),
    Question("q15", 15, "EXIGENT. INTOLERANT", None, {"vermell": "EXIGENT"}),
    Question("q16", 16, "EMPRENEDOR: SOC ENÈRGIC, DE FER COSES AMB EMPENTA. DECIDIT", None, {"vermell": "EMPRENEDOR"}),
    Question("q17", 17, "COMPETITIU", None, {"vermell": "COMPETITIU"}),
    Question("q18", 18, "COOPERATIU: M’AGRADA COOPERAR I TREBALLAR EN GRUP", None, {"verd": "COOPERATIU", "groc": "COOPERATIU"}),
    Question("q19", 19, "M’AGRADA MOLT AJUDAR A LES ALTRES PERSONES", None, {"verd": "AJUDAR", "groc": "AJUDAR"}),
    Question(
        "q20",
        20,
        "CAPFICAT I ABSORT EN LA TASCA. ORIENTAT I CENTRAT A LA TASCA",
        "1: prioritzo les persones abans que la tasca · 4: prioritzo la tasca abans que les persones",
        {"blau": "CAPFICAT"},
    ),
    Question("q21", 21, "ENTUSIASTA: TINC MOLTA IL·LUSIÓ PER FER COSES I LA CONTAGIO ALS ALTRES", None, {"groc": "ENTUSIASTA"}),
    Question("q22", 22, "TINC MOLTES IDEES", None, {"groc": "IDEES"}),
    Question("q23", 23, "CONCILIADOR: AFAVOREIXO LA COMUNICACIÓ ENTRE LES PERSONES", None, {"verd": "CONCILIADOR"}),
    Question("q24", 24, "DISCRET. PRUDENT", None, {"blau": "DISCRET"}),
    Question("q25", 25, "DISCIPLINAT. FORMAL", None, {"blau": "DISCIPLINAT"}),
    Question("q26", 26, "PENSAMENT FERM: QUAN TINC UNA IDEA, LA DEFENSO FINS AL FINAL", None, {"vermell": "FERM"}),
    Question("q27", 27, "IMPACIENT", None, {"vermell": "IMPACIENT", "groc": "IMPACIENT"}),
    Question("q28", 28, "SOCIABLE, AMIGABLE, OPTIMISTA, DIVERTIT", None, {"groc": "SOCIABLE"}),
    Question(
        "q29",
        29,
        "NO M’AGRADEN ELS CANVIS. INDECÍS",
        "1: no tinc problema pels canvis · 4: ho passo malament amb els canvis",
        {"verd": "INDECÍS"},
    ),
    Question("q30", 30, "EM COMUNICO DE FORMA DIRECTA I CLARA", None, {"vermell": "DIRECTE"}),
    Question("q31", 31, "PARLADOR, COMUNICATIU. INDISCRET", None, {"groc": "COMUNICATIU"}),
    Question("q32", 32, "TÍMID, CALLAT, RESERVAT. PRUDENT", None, {"blau": "TÍMID", "verd": "TÍMID"}),
    Question("q33", 33, "BON OIENT: M’AGRADA ESCOLTAR ELS ALTRES SENSE INTERROMPRE", None, {"verd": "OIENT"}),
    Question("q34", 34, "JUNTO PERSONES PER PASSAR BONES ESTONES", None, {"verd": "JUNTO PERSONES"}),
    Question("q35", 35, "COMUNICACIÓ AMB EL COS: ESTÀTIC, POSTURA RÍGIDA, DISTANT", None, {"blau": "ESTÀTIC"}),
    Question("q36", 36, "COMUNICACIÓ AMB EL COS: RÀPID, POSTURA RÍGIDA, BRUSC", None, {"vermell": "BRUSC"}),
    Question("q37", 37, "COMUNICACIÓ AMB EL COS: VITAL, ACTIU, DINÀMIC, IMPULSIU, EFUSIU", None, {"groc": "VITAL"}),
    Question("q38", 38, "COMUNICACIÓ AMB EL COS: LENT, PACÍFIC, TRANQUIL", None, {"verd": "PACÍFIC"}),
    Question("q39", 39, "COS EXPRESSIU i CARA EXPRESSIVA", None, {"groc": "EXPRESSIVA"}),
    Question("q40", 40, "COS INEXPRESSIU i CARA POC EXPRESSIVA", None, {"blau": "INEXPRESSIU"}),
    Question("q41", 41, "COS INEXPRESSIU i CARA EXPRESSIVA", None, {"verd": "CARA EXPRESSIVA"}),
    Question("q42", 42, "GESTICULO AMB LES MANS PERÒ COS INEXPRESSIU i CARA POC EXPRESSIVA", None, {"vermell": "INEXPRESSIU"}),
    Question(
        "q43",
        43,
        "POC CONTACTE FÍSIC-CORPORAL AMB LES ALTRES PERSONES",
        "1: m'encanta el contacte amb el cos · 4: no m'agrada gent que em toquin",
        {"blau": "POC CONTACTE", "vermell": "POC CONTACTE"},
    ),
    Question("q44", 44, "M’AGRADA EL CONTACTE FÍSIC-CORPORAL AMB LES ALTRES PERSONES", None, {"verd": "CONTACTE FÍSIC", "groc": "CONTACTE FÍSIC"}),
    Question(
        "q45",
        45,
        "AMAGO LES MEVES EMOCIONS",
        "1: no amago les meves emocions · 4: sempre amago les meves emocions",
        {"blau": "NO EMOCIÓ"},
    ),
    Question("q46", 46, "EMPÀTIC: EM POSO EN EL LLOC DE L’ALTRA PERSONA", None, {"verd": "EMPÀTIC"}),
    Question(
        "q47",
        47,
        "POC EMPÀTIC: EM COSTA POSAR-ME EN EL LLOC DE L’ALTRA PERSONA",
        "1: em sé posar al lloc dels altres · 4: em costa molt posar-me en el lloc de l'altra persona",
        {"vermell": "POC EMPÀTIC"},
    ),
    Question("q48", 48, "REACTIVITAT EMOCIONAL, IMPULSIVITAT, EXAGERACIÓ", None, {"groc": "EMOCIONAL"}),
)

QUESTION_IDS: tuple[str, ...] = tuple(q.id for q in QUESTIONS)
MAX_SCORE_PER_COLOR = 14 * 4  # 56 punts màxims per color
MAX_TOTAL_SCORE = MAX_SCORE_PER_COLOR * len(COLOR_ORDER)  # 224 punts
