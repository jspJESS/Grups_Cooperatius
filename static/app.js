(() => {
  const STORAGE_KEY = "grups_cooperatius_draft_v1";

  const state = {
    studentName: "",
    classGroup: "",
    accessCode: "",
    questions: [],
    currentIndex: 0,
    answers: {},
    activeTraitTab: "vermell",
    lastResult: null,
  };

  const els = {
    stepWelcome: document.getElementById("step-welcome"),
    stepQuiz: document.getElementById("step-quiz"),
    stepResults: document.getElementById("step-results"),
    welcomeForm: document.getElementById("welcome-form"),
    studentName: document.getElementById("student-name"),
    classGroup: document.getElementById("class-group"),
    accessCode: document.getElementById("access-code"),
    startBtn: document.getElementById("start-btn"),
    welcomeError: document.getElementById("welcome-error"),
    progressLabel: document.getElementById("progress-label"),
    progressPct: document.getElementById("progress-pct"),
    progressFill: document.getElementById("progress-fill"),
    questionNum: document.getElementById("question-num"),
    questionText: document.getElementById("question-text"),
    questionHint: document.getElementById("question-hint"),
    scaleBtns: Array.from(document.querySelectorAll(".scale-btn")),
    quizError: document.getElementById("quiz-error"),
    prevBtn: document.getElementById("prev-btn"),
    nextBtn: document.getElementById("next-btn"),
    submitBtn: document.getElementById("submit-btn"),
    resultHero: document.getElementById("result-hero"),
    resultBars: document.getElementById("result-bars"),
    resultTableBody: document.getElementById("result-table-body"),
    radarContainer: document.getElementById("radar-container"),
    totalSummary: document.getElementById("total-summary"),
    traitTabs: document.getElementById("trait-tabs"),
    traitList: document.getElementById("trait-list"),
    restartBtn: document.getElementById("restart-btn"),
  };

  // Pre-omple codi si ve per URL (?codi=...)
  const params = new URLSearchParams(window.location.search);
  const urlCode = params.get("codi") || params.get("code");
  if (urlCode) {
    els.accessCode.value = urlCode.trim();
  }

  // Recupera esborrany si n'hi ha
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
    if (saved && saved.studentName) {
      els.studentName.value = saved.studentName;
      els.classGroup.value = saved.classGroup || "";
      if (!els.accessCode.value && saved.accessCode) {
        els.accessCode.value = saved.accessCode;
      }
      state.answers = saved.answers || {};
    }
  } catch (_) {}

  function saveDraft() {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          studentName: state.studentName,
          classGroup: state.classGroup,
          accessCode: state.accessCode,
          answers: state.answers,
        })
      );
    } catch (_) {}
  }

  function showSection(section) {
    els.stepWelcome.classList.add("hidden");
    els.stepQuiz.classList.add("hidden");
    els.stepResults.classList.add("hidden");
    section.classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function showError(el, msg) {
    el.textContent = msg;
    el.classList.remove("hidden");
  }

  function clearError(el) {
    el.textContent = "";
    el.classList.add("hidden");
  }

  els.welcomeForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError(els.welcomeError);

    const name = els.studentName.value.trim();
    const group = els.classGroup.value.trim();
    const code = els.accessCode.value.trim();

    if (name.length < 2) {
      showError(els.welcomeError, "Escriu el teu nom i cognoms.");
      return;
    }

    els.startBtn.disabled = true;
    els.startBtn.textContent = "Comprovant codi...";
    try {
      const res = await fetch("/api/verify-code", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ access_code: code }),
      });
      const data = await res.json();
      if (!res.ok) {
        showError(els.welcomeError, data.detail || "Codi d'accés invàlid.");
        return;
      }
      state.studentName = name;
      state.classGroup = group;
      state.accessCode = code;
      state.questions = data.questions;
      // Salta a la primera pregunta sense respondre si hi havia esborrany
      const firstUnanswered = state.questions.findIndex((q) => !state.answers[q.id]);
      state.currentIndex = firstUnanswered >= 0 ? firstUnanswered : 0;
      saveDraft();
      renderQuestion();
      showSection(els.stepQuiz);
    } catch (_) {
      showError(els.welcomeError, "No s'ha pogut connectar amb el servidor.");
    } finally {
      els.startBtn.disabled = false;
      els.startBtn.textContent = "Començar el test";
    }
  });

  function renderQuestion() {
    clearError(els.quizError);
    const total = state.questions.length;
    const q = state.questions[state.currentIndex];
    const answeredCount = state.questions.filter((item) => state.answers[item.id]).length;
    const pct = Math.round((answeredCount / total) * 100);

    els.progressLabel.textContent = `Pregunta ${state.currentIndex + 1} de ${total} (${answeredCount} respostes)`;
    els.progressPct.textContent = `${pct}%`;
    els.progressFill.style.width = `${pct}%`;

    els.questionNum.textContent = `Ítem ${q.number} / ${total}`;
    els.questionText.textContent = q.text;
    if (q.hint) {
      els.questionHint.textContent = q.hint;
      els.questionHint.classList.remove("hidden");
    } else {
      els.questionHint.classList.add("hidden");
    }

    const currentVal = state.answers[q.id];
    els.scaleBtns.forEach((btn) => {
      const val = Number(btn.dataset.val);
      btn.classList.toggle("selected", val === currentVal);
    });

    els.prevBtn.disabled = state.currentIndex === 0;
    const isLast = state.currentIndex === total - 1;
    els.nextBtn.classList.toggle("hidden", isLast);
    els.submitBtn.classList.toggle("hidden", !isLast);
  }

  function selectValue(val) {
    const q = state.questions[state.currentIndex];
    state.answers[q.id] = val;
    saveDraft();
    renderQuestion();

    if (state.currentIndex < state.questions.length - 1) {
      setTimeout(() => {
        if (state.currentIndex < state.questions.length - 1) {
          state.currentIndex += 1;
          renderQuestion();
        }
      }, 150);
    }
  }

  els.scaleBtns.forEach((btn) => {
    btn.addEventListener("click", () => selectValue(Number(btn.dataset.val)));
  });

  els.prevBtn.addEventListener("click", () => {
    if (state.currentIndex > 0) {
      state.currentIndex -= 1;
      renderQuestion();
    }
  });

  els.nextBtn.addEventListener("click", () => {
    const q = state.questions[state.currentIndex];
    if (!state.answers[q.id]) {
      showError(els.quizError, "Tria una puntuació de l'1 al 4 abans de continuar.");
      return;
    }
    if (state.currentIndex < state.questions.length - 1) {
      state.currentIndex += 1;
      renderQuestion();
    }
  });

  document.addEventListener("keydown", (e) => {
    if (els.stepQuiz.classList.contains("hidden")) return;
    if (["1", "2", "3", "4"].includes(e.key)) {
      selectValue(Number(e.key));
    } else if (e.key === "ArrowLeft" && state.currentIndex > 0) {
      state.currentIndex -= 1;
      renderQuestion();
    } else if (e.key === "ArrowRight" && state.currentIndex < state.questions.length - 1 && state.answers[state.questions[state.currentIndex].id]) {
      state.currentIndex += 1;
      renderQuestion();
    }
  });

  els.submitBtn.addEventListener("click", async () => {
    clearError(els.quizError);
    const missingIdx = state.questions.findIndex((q) => !state.answers[q.id]);
    if (missingIdx >= 0) {
      state.currentIndex = missingIdx;
      renderQuestion();
      showError(els.quizError, `Falta respondre la pregunta ${missingIdx + 1}.`);
      return;
    }

    els.submitBtn.disabled = true;
    els.submitBtn.textContent = "Calculant i enviant...";
    try {
      const res = await fetch("/api/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          access_code: state.accessCode,
          student_name: state.studentName,
          class_group: state.classGroup,
          answers: state.answers,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        showError(els.quizError, data.detail || "Error en enviar les respostes.");
        return;
      }
      localStorage.removeItem(STORAGE_KEY);
      state.lastResult = data;
      state.activeTraitTab = data.predominant_color;
      renderResults(data);
      showSection(els.stepResults);
    } catch (_) {
      showError(els.quizError, "Error de connexió en enviar les respostes.");
    } finally {
      els.submitBtn.disabled = false;
      els.submitBtn.textContent = "Finalitzar i veure resultats";
    }
  });

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function renderResults(data) {
    const p = data.predominant_profile;
    const s = data.secondary_profile;
    const tieText =
      data.tied_top_colors && data.tied_top_colors.length > 1
        ? `<p class="small muted" style="margin-top:0.5rem;">Nota: hi ha un empat en primera posició entre: ${data.tied_top_colors
            .map((c) => escapeHtml(c.toUpperCase()))
            .join(", ")}.</p>`
        : "";

    els.resultHero.className = `hero-result hero-${p.key}`;
    els.resultHero.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:1rem; flex-wrap:wrap;">
        <div>
          <span class="badge badge-${p.key}">Color predominant</span>
          <h1 style="margin:0.4rem 0 0.25rem;">${escapeHtml(data.student_name)} — ${escapeHtml(p.name)}</h1>
          <p style="font-weight:600; margin:0 0 0.75rem;">${escapeHtml(p.tagline)}</p>
        </div>
        <span class="badge badge-${s.key}">2n color: ${escapeHtml(s.name)}</span>
      </div>
      <p style="margin:0 0 0.75rem;">${escapeHtml(p.description)}</p>
      <p style="margin:0 0 0.5rem;"><strong>Rol en un grup cooperatiu:</strong> ${escapeHtml(p.group_role)}</p>
      <p style="margin:0 0 0.5rem;"><strong>Punts forts:</strong> ${p.strengths.map(escapeHtml).join(" · ")}</p>
      <p class="small muted" style="margin:0;"><strong>Consell per créixer:</strong> ${escapeHtml(p.watch_out)}</p>
      ${tieText}
    `;

    // Barres i taula
    els.resultBars.innerHTML = data.colors
      .map(
        (c) => `
      <div class="bar-row">
        <div class="bar-header">
          <span>${escapeHtml(c.name)}</span>
          <span>${c.score} / ${c.max_score} pts (${c.occupancy_pct}% ocupació)</span>
        </div>
        <div class="bar-track">
          <div class="bar-fill fill-${c.key}" style="width:${c.occupancy_pct}%"></div>
        </div>
      </div>`
      )
      .join("");

    els.resultTableBody.innerHTML = data.colors
      .map(
        (c) => `
      <tr>
        <td><span class="badge badge-${c.key}">${escapeHtml(c.name)}</span></td>
        <td><strong>${c.score}</strong></td>
        <td>${c.share_pct}%</td>
        <td>${c.occupancy_pct}%</td>
      </tr>`
      )
      .join("");

    els.totalSummary.textContent = `Puntuació total: ${data.total_score} / 224 (${data.total_occupancy_pct}% d'ocupació global)`;
    els.radarContainer.innerHTML = buildRadarSvg(data.colors);

    renderTraitTabs(data);
  }

  function renderTraitTabs(data) {
    els.traitTabs.innerHTML = data.colors
      .map(
        (c) => `
      <button type="button" class="tab-btn ${c.key === state.activeTraitTab ? "active" : ""}" data-tab="${c.key}">
        ${escapeHtml(c.name)} (${c.score})
      </button>`
      )
      .join("");

    els.traitTabs.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeTraitTab = btn.dataset.tab;
        renderTraitTabs(data);
      });
    });

    const selected = data.colors.find((c) => c.key === state.activeTraitTab) || data.colors[0];
    els.traitList.innerHTML = selected.traits
      .map(
        (t) => `
      <div class="trait-item" title="${escapeHtml(t.question_text)}">
        <span>${escapeHtml(t.trait)}</span>
        <span class="trait-score">${t.value}</span>
      </div>`
      )
      .join("");
  }

  function buildRadarSvg(colors) {
    // 4 eixos: dalt (Vermell), dreta (Groc), baix (Verd), esquerra (Blau)
    const byKey = Object.fromEntries(colors.map((c) => [c.key, c]));
    const cx = 150;
    const cy = 150;
    const maxR = 100;
    const axes = [
      { key: "vermell", label: "Vermell", dx: 0, dy: -1, color: "#e11d48", lx: 150, ly: 24, anchor: "middle" },
      { key: "groc", label: "Groc", dx: 1, dy: 0, color: "#d97706", lx: 262, ly: 155, anchor: "start" },
      { key: "verd", label: "Verd", dx: 0, dy: 1, color: "#16a34a", lx: 150, ly: 282, anchor: "middle" },
      { key: "blau", label: "Blau", dx: -1, dy: 0, color: "#2563eb", lx: 38, ly: 155, anchor: "end" },
    ];

    const rings = [0.25, 0.5, 0.75, 1].map((r) => {
      const d = r * maxR;
      return `<polygon points="${cx},${cy - d} ${cx + d},${cy} ${cx},${cy + d} ${cx - d},${cy}" fill="none" stroke="#e2e8f0" stroke-width="1"/>`;
    });

    const pts = axes.map((a) => {
      const ratio = byKey[a.key].occupancy;
      return `${(cx + a.dx * ratio * maxR).toFixed(1)},${(cy + a.dy * ratio * maxR).toFixed(1)}`;
    });

    const dots = axes.map((a) => {
      const ratio = byKey[a.key].occupancy;
      const px = (cx + a.dx * ratio * maxR).toFixed(1);
      const py = (cy + a.dy * ratio * maxR).toFixed(1);
      return `<circle cx="${px}" cy="${py}" r="5" fill="${a.color}" stroke="#fff" stroke-width="2"/>`;
    });

    const labels = axes.map(
      (a) =>
        `<text x="${a.lx}" y="${a.ly}" text-anchor="${a.anchor}" font-size="12" font-weight="700" fill="${a.color}">${a.label} (${byKey[a.key].occupancy_pct}%)</text>`
    );

    return `
      <svg viewBox="0 0 300 300" width="100%" height="auto" role="img" aria-label="Gràfic radar dels 4 colors">
        ${rings.join("")}
        <line x1="${cx}" y1="${cy - maxR}" x2="${cx}" y2="${cy + maxR}" stroke="#cbd5e1" stroke-width="1"/>
        <line x1="${cx - maxR}" y1="${cy}" x2="${cx + maxR}" y2="${cy}" stroke="#cbd5e1" stroke-width="1"/>
        <polygon points="${pts.join(" ")}" fill="rgba(30, 41, 59, 0.16)" stroke="#1e293b" stroke-width="2.5"/>
        ${dots.join("")}
        ${labels.join("")}
      </svg>`;
  }

  els.restartBtn.addEventListener("click", () => {
    state.answers = {};
    state.currentIndex = 0;
    els.studentName.value = "";
    showSection(els.stepWelcome);
  });
})();
