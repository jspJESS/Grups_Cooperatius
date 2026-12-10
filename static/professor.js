(() => {
  const COLOR_LABELS = {
    vermell: "Vermell",
    groc: "Groc",
    verd: "Verd",
    blau: "Blau",
  };

  const state = {
    submissions: [],
    classGroups: [],
    groups: [],
    accessCode: "",
    backend: "sqlite",
  };

  const els = {
    loginView: document.getElementById("login-view"),
    dashboardView: document.getElementById("dashboard-view"),
    defaultKeyWarning: document.getElementById("default-key-warning"),
    persistenceBanner: document.getElementById("persistence-banner"),
    loginForm: document.getElementById("login-form"),
    teacherKey: document.getElementById("teacher-key"),
    loginError: document.getElementById("login-error"),
    logoutBtn: document.getElementById("logout-btn"),
    configForm: document.getElementById("config-form"),
    cfgAccessCode: document.getElementById("cfg-access-code"),
    cfgIsOpen: document.getElementById("cfg-is-open"),
    configMsg: document.getElementById("config-msg"),
    copyLinkBtn: document.getElementById("copy-link-btn"),
    refreshBtn: document.getElementById("refresh-btn"),
    kpiTotal: document.getElementById("kpi-total"),
    kpiVermell: document.getElementById("kpi-vermell"),
    kpiGroc: document.getElementById("kpi-groc"),
    kpiVerd: document.getElementById("kpi-verd"),
    kpiBlau: document.getElementById("kpi-blau"),
    groupClassFilter: document.getElementById("group-class-filter"),
    groupSize: document.getElementById("group-size"),
    groupMode: document.getElementById("group-mode"),
    generateGroupsBtn: document.getElementById("generate-groups-btn"),
    groupsSavedStatus: document.getElementById("groups-saved-status"),
    groupsActions: document.getElementById("groups-actions"),
    groupsContainer: document.getElementById("groups-container"),
    exportGroupsBtn: document.getElementById("export-groups-btn"),
    printGroupsBtn: document.getElementById("print-groups-btn"),
    clearGroupsBtn: document.getElementById("clear-groups-btn"),
    backupJsonBtn: document.getElementById("backup-json-btn"),
    restoreJsonBtn: document.getElementById("restore-json-btn"),
    importCsvBtn: document.getElementById("import-csv-btn"),
    importGroupsCsvBtn: document.getElementById("import-groups-csv-btn"),
    restoreJsonInput: document.getElementById("restore-json-input"),
    importCsvInput: document.getElementById("import-csv-input"),
    importGroupsCsvInput: document.getElementById("import-groups-csv-input"),
    backupMsg: document.getElementById("backup-msg"),
    searchStudent: document.getElementById("search-student"),
    filterColor: document.getElementById("filter-color"),
    exportCsvBtn: document.getElementById("export-csv-btn"),
    clearAllBtn: document.getElementById("clear-all-btn"),
    submissionsTbody: document.getElementById("submissions-tbody"),
    detailModal: document.getElementById("detail-modal"),
    modalTitle: document.getElementById("modal-title"),
    modalBody: document.getElementById("modal-body"),
    closeModalBtn: document.getElementById("close-modal-btn"),
  };

  function escapeHtml(str) {
    return String(str)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function renderPersistenceBanner(backend) {
    state.backend = backend;
    if (backend === "postgresql") {
      els.persistenceBanner.className = "alert alert-success no-print";
      els.persistenceBanner.innerHTML =
        "✓ <strong>Base de dades permanent connectada (PostgreSQL).</strong> Els resultats i els grups cooperatius queden desats encara que el servidor es reiniciï.";
    } else {
      els.persistenceBanner.className = "alert alert-warn no-print";
      els.persistenceBanner.innerHTML =
        "⚠ <strong>Mode SQLite local (temporal al pla gratuït de Render).</strong> Per conservar dades entre dies sense reiniciar-se, configura <code>DATABASE_URL</code> (PostgreSQL gratuït) o descarrega una còpia <code>.json</code> abans de tancar.";
    }
  }

  function showBackupMessage(text, isError = false) {
    els.backupMsg.className = `alert ${isError ? "alert-error" : "alert-success"}`;
    els.backupMsg.textContent = text;
    els.backupMsg.classList.remove("hidden");
  }

  async function init() {
    const res = await fetch("/api/teacher/status");
    const status = await res.json();
    renderPersistenceBanner(status.backend || "sqlite");
    if (status.using_default_key) {
      els.defaultKeyWarning.classList.remove("hidden");
    }
    if (status.authenticated) {
      await showDashboard();
    }
  }

  els.loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.loginError.classList.add("hidden");
    const res = await fetch("/api/teacher/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ teacher_key: els.teacherKey.value }),
    });
    const data = await res.json();
    if (!res.ok) {
      els.loginError.textContent = data.detail || "Error d'autenticació.";
      els.loginError.classList.remove("hidden");
      return;
    }
    els.teacherKey.value = "";
    await showDashboard();
  });

  els.logoutBtn.addEventListener("click", async () => {
    await fetch("/api/teacher/logout", { method: "POST" });
    els.dashboardView.classList.add("hidden");
    els.logoutBtn.classList.add("hidden");
    els.loginView.classList.remove("hidden");
  });

  async function showDashboard() {
    els.loginView.classList.add("hidden");
    els.dashboardView.classList.remove("hidden");
    els.logoutBtn.classList.remove("hidden");
    await Promise.all([loadConfig(), loadSubmissions(), loadSavedGroups()]);
  }

  async function loadConfig() {
    const res = await fetch("/api/teacher/config");
    if (!res.ok) return;
    const cfg = await res.json();
    state.accessCode = cfg.access_code;
    els.cfgAccessCode.value = cfg.access_code;
    els.cfgIsOpen.value = String(cfg.is_open);
    if (cfg.backend) renderPersistenceBanner(cfg.backend);
  }

  els.configForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    els.configMsg.classList.add("hidden");
    const res = await fetch("/api/teacher/config", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        access_code: els.cfgAccessCode.value.trim(),
        is_open: els.cfgIsOpen.value === "true",
      }),
    });
    const data = await res.json();
    if (res.ok) {
      state.accessCode = data.access_code;
      els.configMsg.textContent = `Configuració desada. Codi actiu: ${data.access_code} (${data.is_open ? "obert" : "tancat"}).`;
      els.configMsg.classList.remove("hidden");
    }
  });

  els.copyLinkBtn.addEventListener("click", async () => {
    const url = `${window.location.origin}/?codi=${encodeURIComponent(state.accessCode)}`;
    try {
      await navigator.clipboard.writeText(url);
      els.copyLinkBtn.textContent = "Enllaç copiat!";
      setTimeout(() => {
        els.copyLinkBtn.textContent = "Copiar enllaç amb codi";
      }, 2000);
    } catch (_) {
      window.prompt("Copia aquest enllaç per als alumnes:", url);
    }
  });

  async function loadSubmissions() {
    const classGroup = els.groupClassFilter.value;
    const query = classGroup ? `?class_group=${encodeURIComponent(classGroup)}` : "";
    const res = await fetch(`/api/teacher/submissions${query}`);
    if (!res.ok) return;
    const data = await res.json();
    state.submissions = data.submissions;
    state.classGroups = data.class_groups;

    const prevVal = els.groupClassFilter.value;
    els.groupClassFilter.innerHTML =
      `<option value="">Tots els grups</option>` +
      state.classGroups
        .map((g) => `<option value="${escapeHtml(g)}">${escapeHtml(g)}</option>`)
        .join("");
    els.groupClassFilter.value = state.classGroups.includes(prevVal) ? prevVal : "";

    els.kpiTotal.textContent = data.total;
    els.kpiVermell.textContent = data.color_counts.vermell;
    els.kpiGroc.textContent = data.color_counts.groc;
    els.kpiVerd.textContent = data.color_counts.verd;
    els.kpiBlau.textContent = data.color_counts.blau;

    renderTable();
  }

  async function loadSavedGroups() {
    const classGroup = els.groupClassFilter.value;
    const query = classGroup ? `?class_group=${encodeURIComponent(classGroup)}` : "";
    const res = await fetch(`/api/teacher/groups${query}`);
    if (!res.ok) return;
    const data = await res.json();
    state.groups = data.groups || [];
    updateSavedStatus(data.updated_at);
    renderGroups();
  }

  function updateSavedStatus(updatedAt) {
    if (!state.groups.length || !updatedAt) {
      els.groupsSavedStatus.textContent = "";
      return;
    }
    els.groupsSavedStatus.textContent = `· Equips desats (${updatedAt.replace("T", " ").slice(0, 16)} UTC)`;
  }

  els.refreshBtn.addEventListener("click", async () => {
    await Promise.all([loadSubmissions(), loadSavedGroups()]);
  });
  els.groupClassFilter.addEventListener("change", async () => {
    await Promise.all([loadSubmissions(), loadSavedGroups()]);
  });
  els.searchStudent.addEventListener("input", renderTable);
  els.filterColor.addEventListener("change", renderTable);

  function renderTable() {
    const q = els.searchStudent.value.trim().toLowerCase();
    const colorFilter = els.filterColor.value;

    const filtered = state.submissions.filter((sub) => {
      if (q && !sub.student_name.toLowerCase().includes(q)) return false;
      if (colorFilter && sub.predominant_color !== colorFilter) return false;
      return true;
    });

    if (filtered.length === 0) {
      els.submissionsTbody.innerHTML = `<tr><td colspan="9" class="muted" style="text-align:center; padding:1.5rem;">Encara no hi ha cap resposta amb aquests filtres.</td></tr>`;
      return;
    }

    els.submissionsTbody.innerHTML = filtered
      .map(
        (sub) => `
      <tr>
        <td><strong>${escapeHtml(sub.student_name)}</strong></td>
        <td>${escapeHtml(sub.class_group || "—")}</td>
        <td><span class="badge badge-${sub.predominant_color}">${COLOR_LABELS[sub.predominant_color]}</span></td>
        <td><span class="badge badge-${sub.secondary_color}">${COLOR_LABELS[sub.secondary_color]}</span></td>
        <td>${sub.sums.vermell}</td>
        <td>${sub.sums.groc}</td>
        <td>${sub.sums.verd}</td>
        <td>${sub.sums.blau}</td>
        <td>
          <button type="button" class="btn btn-secondary btn-sm" data-view="${sub.id}">Detall</button>
          <button type="button" class="btn btn-danger btn-sm" data-del="${sub.id}">Esborrar</button>
        </td>
      </tr>`
      )
      .join("");

    els.submissionsTbody.querySelectorAll("[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sub = state.submissions.find((s) => s.id === Number(btn.dataset.view));
        if (sub) openDetailModal(sub);
      });
    });

    els.submissionsTbody.querySelectorAll("[data-del]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.del);
        if (!window.confirm("Vols esborrar aquest registre?")) return;
        const res = await fetch(`/api/teacher/submissions/${id}`, { method: "DELETE" });
        if (res.ok) await loadSubmissions();
      });
    });
  }

  function openDetailModal(sub) {
    els.modalTitle.textContent = `${sub.student_name}${sub.class_group ? ` (${sub.class_group})` : ""}`;
    const rows = sub.colors
      .map((c) => {
        const traitsHtml =
          c.traits && c.traits.length
            ? `<div class="traits-list" style="margin-top:0.4rem;">
                ${c.traits
                  .map(
                    (t) =>
                      `<div class="trait-item"><span>${escapeHtml(t.trait)}</span><span class="trait-score">${t.value}</span></div>`
                  )
                  .join("")}
              </div>`
            : `<p class="small muted" style="margin:0.25rem 0 0;">Registre importat des de CSV (resum per color).</p>`;

        return `
      <div style="margin-bottom:0.85rem;">
        <div class="bar-header">
          <span class="badge badge-${c.key}">${escapeHtml(c.name)}</span>
          <span>${c.score} / ${c.max_score} pts · ${c.occupancy_pct}% ocupació · ${c.share_pct}% distribució</span>
        </div>
        ${traitsHtml}
      </div>`;
      })
      .join("");

    els.modalBody.innerHTML = `
      <p><strong>Color predominant:</strong> <span class="badge badge-${sub.predominant_color}">${COLOR_LABELS[sub.predominant_color]}</span>
      &nbsp;·&nbsp; <strong>2n color:</strong> <span class="badge badge-${sub.secondary_color}">${COLOR_LABELS[sub.secondary_color]}</span></p>
      <hr style="border:none; border-top:1px solid var(--border); margin:1rem 0;">
      ${rows}
    `;
    els.detailModal.classList.remove("hidden");
  }

  els.closeModalBtn.addEventListener("click", () => els.detailModal.classList.add("hidden"));
  els.detailModal.addEventListener("click", (e) => {
    if (e.target === els.detailModal) els.detailModal.classList.add("hidden");
  });

  els.exportCsvBtn.addEventListener("click", () => {
    const classGroup = els.groupClassFilter.value;
    const query = classGroup ? `?class_group=${encodeURIComponent(classGroup)}` : "";
    window.location.href = `/api/teacher/export.csv${query}`;
  });

  els.clearAllBtn.addEventListener("click", async () => {
    const classGroup = els.groupClassFilter.value;
    const targetText = classGroup ? `del grup "${classGroup}"` : "de TOTS els alumnes";
    if (!window.confirm(`Segur que vols esborrar les respostes ${targetText}? Aquesta acció no es pot desfer.`)) {
      return;
    }
    const query = classGroup ? `?class_group=${encodeURIComponent(classGroup)}` : "";
    const res = await fetch(`/api/teacher/submissions${query}`, { method: "DELETE" });
    if (res.ok) {
      state.groups = [];
      updateSavedStatus(null);
      renderGroups();
      await loadSubmissions();
    }
  });

  // --- GENERADOR DE GRUPS PERSISTENTS ---
  els.generateGroupsBtn.addEventListener("click", async () => {
    const res = await fetch("/api/teacher/groups", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        group_size: Number(els.groupSize.value) || 4,
        mode: els.groupMode.value,
        class_group: els.groupClassFilter.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      window.alert(data.detail || "No s'han pogut generar els grups.");
      return;
    }
    state.groups = data.groups;
    updateSavedStatus(data.updated_at);
    renderGroups();
  });

  async function persistCurrentGroups() {
    const res = await fetch("/api/teacher/groups", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        class_group: els.groupClassFilter.value,
        groups: state.groups,
      }),
    });
    if (res.ok) {
      const data = await res.json();
      updateSavedStatus(data.updated_at);
    }
  }

  function renderGroups() {
    if (!state.groups.length) {
      els.groupsContainer.innerHTML = `<p class="muted small">Prem <strong>Generar grups</strong> quan tinguis respostes per veure i desar la proposta d'equips.</p>`;
      els.groupsActions.classList.add("hidden");
      return;
    }

    els.groupsActions.classList.remove("hidden");
    const groupOptions = state.groups
      .map((g, idx) => `<option value="${idx}">${escapeHtml(g.name)}</option>`)
      .join("");

    els.groupsContainer.innerHTML = state.groups
      .map((group, gIdx) => {
        const distinct = new Set(group.members.map((m) => m.predominant_color)).size;
        const membersHtml = group.members
          .map(
            (m, mIdx) => `
          <div class="member-row">
            <div style="min-width:0;">
              <div style="font-weight:600; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(m.student_name)}</div>
              <div style="display:flex; gap:0.3rem; align-items:center; margin-top:0.15rem;">
                <span class="badge badge-${m.predominant_color}" style="font-size:0.74rem; padding:0.12rem 0.5rem;">${COLOR_LABELS[m.predominant_color]}</span>
                <span class="small muted">2n: ${COLOR_LABELS[m.secondary_color]}</span>
              </div>
            </div>
            <select class="member-select" aria-label="Moure alumne d'equip" data-from-group="${gIdx}" data-member-idx="${mIdx}">
              ${groupOptions}
            </select>
          </div>`
          )
          .join("");

        return `
          <div class="group-card">
            <div class="group-card-header">
              <strong>${escapeHtml(group.name)} (${group.members.length})</strong>
              <span class="small muted">${distinct}/4 colors</span>
            </div>
            ${membersHtml}
          </div>`;
      })
      .join("");

    els.groupsContainer.querySelectorAll(".member-select").forEach((sel) => {
      const fromGroup = Number(sel.dataset.fromGroup);
      const memberIdx = Number(sel.dataset.memberIdx);
      sel.value = String(fromGroup);
      sel.addEventListener("change", async () => {
        const toGroup = Number(sel.value);
        if (toGroup === fromGroup) return;
        const [moved] = state.groups[fromGroup].members.splice(memberIdx, 1);
        state.groups[toGroup].members.push(moved);
        state.groups.forEach((g) => {
          g.size = g.members.length;
        });
        renderGroups();
        await persistCurrentGroups();
      });
    });
  }

  els.clearGroupsBtn.addEventListener("click", async () => {
    if (!window.confirm("Vols esborrar els equips desats d'aquesta vista?")) return;
    const classGroup = els.groupClassFilter.value;
    const query = classGroup ? `?class_group=${encodeURIComponent(classGroup)}` : "";
    const res = await fetch(`/api/teacher/groups${query}`, { method: "DELETE" });
    if (res.ok) {
      state.groups = [];
      updateSavedStatus(null);
      renderGroups();
    }
  });

  els.exportGroupsBtn.addEventListener("click", async () => {
    const res = await fetch("/api/teacher/groups/export.csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ groups: state.groups }),
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "grups_cooperatius.csv";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  });

  els.printGroupsBtn.addEventListener("click", () => window.print());

  // --- CÒPIA DE SEGURETAT I IMPORTACIÓ ---
  els.backupJsonBtn.addEventListener("click", () => {
    window.location.href = "/api/teacher/backup.json";
  });

  els.restoreJsonBtn.addEventListener("click", () => {
    els.restoreJsonInput.value = "";
    els.restoreJsonInput.click();
  });

  els.restoreJsonInput.addEventListener("change", async () => {
    const file = els.restoreJsonInput.files[0];
    if (!file) return;
    const replaceExisting = window.confirm(
      "Vols SUBSTITUIR les dades actuals per les de la còpia? (Acceptar = Substituir · Cancel·lar = Afegir-les a les existents)"
    );
    const content = await file.text();
    const res = await fetch("/api/teacher/restore.json", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content, replace_existing: replaceExisting }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBackupMessage(data.detail || "No s'ha pogut restaurar la còpia.", true);
      return;
    }
    showBackupMessage(
      `✓ Còpia restaurada: ${data.imported_submissions} alumnes i ${data.restored_group_sets} conjunts d'equips.`
    );
    await Promise.all([loadConfig(), loadSubmissions(), loadSavedGroups()]);
  });

  els.importCsvBtn.addEventListener("click", () => {
    els.importCsvInput.value = "";
    els.importCsvInput.click();
  });

  els.importCsvInput.addEventListener("change", async () => {
    const file = els.importCsvInput.files[0];
    if (!file) return;
    const content = await file.text();
    const res = await fetch("/api/teacher/import-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        content,
        class_group: els.groupClassFilter.value,
        replace_existing: false,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBackupMessage(data.detail || "No s'ha pogut importar el CSV de resultats.", true);
      return;
    }
    showBackupMessage(`✓ Importats ${data.imported} alumnes des del CSV.`);
    await loadSubmissions();
  });

  els.importGroupsCsvBtn.addEventListener("click", () => {
    els.importGroupsCsvInput.value = "";
    els.importGroupsCsvInput.click();
  });

  els.importGroupsCsvInput.addEventListener("change", async () => {
    const file = els.importGroupsCsvInput.files[0];
    if (!file) return;
    const content = await file.text();
    const res = await fetch("/api/teacher/import-groups-csv", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        content,
        class_group: els.groupClassFilter.value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showBackupMessage(data.detail || "No s'ha pogut importar el CSV d'equips.", true);
      return;
    }
    state.groups = data.groups;
    updateSavedStatus(data.updated_at);
    renderGroups();
    showBackupMessage(`✓ Importats i desats ${data.total_groups} equips cooperatius des del CSV.`);
  });

  init();
})();
