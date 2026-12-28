/* SmartRobor AI V7.7.2 — Protected 7-Section Researcher Admin Script (Strict CSP Safe, In-Memory Token Only, 5-State Analytics & Filters) */
(function () {
  "use strict";

  let adminToken = "";

  function $(id) { return document.getElementById(id); }

  async function adminFetch(url, method, body) {
    const opts = {
      method: method || "GET",
      headers: {
        "Content-Type": "application/json",
        "X-Researcher-Token": adminToken,
      },
    };
    if (body !== undefined) opts.body = JSON.stringify(body);
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
  }

  function switchAdminTab(tabName) {
    document.querySelectorAll("button[data-adm-tab]").forEach((b) => b.classList.toggle("active", b.dataset.admTab === tabName));
    document.querySelectorAll(".admin-panel").forEach((p) => p.classList.toggle("active", p.id === `adm-tab-${tabName}`));
  }

  async function loadFeedbackOnly() {
    const mode = $("adm-view-mode").value;
    const q = $("fb-filter-q").value;
    const search = $("fb-search").value.trim();
    const qs = new URLSearchParams({ mode });
    if (q) qs.set("question_code", q);
    if (search) qs.set("search", search);
    const fb = await adminFetch(`/api/v7_7/admin/feedback?${qs.toString()}`);
    renderFeedbackTable(fb.entries || [], mode);
  }

  function renderFeedbackTable(entries, mode) {
    const fbody = $("adm-feedback-tbody");
    fbody.innerHTML = "";
    if (!entries.length) {
      const tr = document.createElement("tr");
      tr.innerHTML = `<td colspan="6" style="text-align:center;color:#475569;">No feedback recorded in ${mode} mode.</td>`;
      fbody.appendChild(tr);
      return;
    }
    entries.forEach((e) => {
      const tr = document.createElement("tr");
      [e.participant_id, e.participant_group, e.question_code, e.response_text].forEach((val) => {
        const td = document.createElement("td");
        td.textContent = String(val);
        tr.appendChild(td);
      });
      // Optional qualitative coding tag editor
      const tdCode = document.createElement("td");
      const wrap = document.createElement("div");
      wrap.style.display = "flex";
      wrap.style.gap = "4px";
      const inp = document.createElement("input");
      inp.type = "text";
      inp.value = e.researcher_code_tag || "";
      inp.placeholder = "Theme tag...";
      inp.style.minWidth = "110px";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "btn btn-secondary btn-sm";
      btn.textContent = "Save";
      btn.addEventListener("click", async () => {
        if (!inp.value.trim()) return;
        await adminFetch(`/api/v7_7/admin/feedback/${e.feedback_id}/code`, "POST", {
          researcher_code_tag: inp.value.trim(),
        });
        btn.textContent = "Saved";
      });
      wrap.appendChild(inp);
      wrap.appendChild(btn);
      tdCode.appendChild(wrap);
      tr.appendChild(tdCode);

      const tdTs = document.createElement("td");
      tdTs.textContent = String(e.recorded_at || "");
      tr.appendChild(tdTs);
      fbody.appendChild(tr);
    });
  }

  async function loadDashboard() {
    const mode = $("adm-view-mode").value;
    const qver = $("adm-filter-qver") ? $("adm-filter-qver").value : "";
    const group = $("adm-filter-group") ? $("adm-filter-group").value : "";
    const scenario = $("adm-filter-scenario") ? $("adm-filter-scenario").value : "";
    const cstatus = $("adm-filter-status") ? $("adm-filter-status").value : "";
    const dfrom = $("adm-filter-from") ? $("adm-filter-from").value.trim() : "";
    const dto = $("adm-filter-to") ? $("adm-filter-to").value.trim() : "";

    const ovQs = new URLSearchParams({ mode });
    if (qver) ovQs.set("questionnaire_version", qver);
    if (group) ovQs.set("participant_group", group);
    if (scenario) ovQs.set("scenario_code", scenario);
    if (dfrom) ovQs.set("date_from", dfrom);
    if (dto) ovQs.set("date_to", dto);

    const pQs = new URLSearchParams({ mode });
    if (group) pQs.set("participant_group", group);
    if (cstatus) pQs.set("completion_status", cstatus);

    const [overview, parts, fb, cfg] = await Promise.all([
      adminFetch(`/api/v7_7/admin/overview?${ovQs.toString()}`),
      adminFetch(`/api/v7_7/admin/participants?${pQs.toString()}`),
      adminFetch(`/api/v7_7/admin/feedback?mode=${encodeURIComponent(mode)}`),
      adminFetch("/api/v7_7/admin/config"),
    ]);

    const activeMode = overview.study.active_mode;
    const badge = $("adm-active-mode-badge");
    badge.textContent = `ACTIVE: ${activeMode}`;
    badge.className = `mode-badge mode-${activeMode}`;
    $("adm-meta-pill").textContent = `V${overview.version} · ${overview.study.questionnaire_version}`;

    const mc = overview.mode_counts || {};
    const curMc = mc[mode] || {};
    const st = overview.statistics_summary;
    const meta = overview.study.researcher_metadata || {};

    // Tab 1: Overview KPIs
    $("ov-active-mode").textContent = activeMode;
    $("ov-approval").textContent = meta.ethics_review_status || "PENDING";
    $("ov-qver").textContent = overview.study.questionnaire_version || "-";
    $("ov-state").textContent = st.statistical_state || st.status;
    $("ov-total").textContent = String(curMc.total_participants || 0);
    $("ov-consented").textContent = String(curMc.consents_accepted || 0);
    $("ov-completed").textContent = String(curMc.submitted || 0);
    $("ov-inc-wdr").textContent = `${curMc.active_in_progress || 0} / ${curMc.withdrawn || 0}`;
    $("kpi-real-sub").textContent = String((mc.REAL && mc.REAL.submitted) || 0);
    $("kpi-pilot-sub").textContent = String((mc.PILOT && mc.PILOT.submitted) || 0);
    $("kpi-test-sub").textContent = String((mc.TEST && mc.TEST.submitted) || 0);
    const avgDur = st.average_completion_duration_sec != null ? `${Math.round(st.average_completion_duration_sec)}s` : "N/A";
    $("ov-pct-dur").textContent = `${st.recruitment_progress.completion_pct}% · ${avgDur}`;

    const rst = st.response_status_totals || {};
    const validNum = rst.ANSWERED || 0;
    const naNum = rst.NOT_APPLICABLE || 0;
    const missNum = (rst.UNANSWERED || 0) + (rst.SKIPPED_BY_PARTICIPANT || 0);
    const denom = validNum + naNum + missNum;
    if ($("ov-valid-num")) $("ov-valid-num").textContent = String(validNum);
    if ($("ov-na-num")) $("ov-na-num").textContent = String(naNum);
    if ($("ov-unans-num")) $("ov-unans-num").textContent = String(missNum);
    if ($("ov-valid-pct")) $("ov-valid-pct").textContent = denom > 0 ? `${((validNum / denom) * 100).toFixed(1)}%` : "N/A";

    const msgEn = st.message || "";
    const msgKm = st.message_km || "";
    $("adm-status-banner").textContent = msgKm ? `${msgEn} | ${msgKm}` : msgEn;

    // Small-cell-suppressed demographics
    const demoBox = $("adm-demo-box");
    demoBox.innerHTML = "";
    const pg = (st.demographics && st.demographics.participant_group) || null;
    if (!pg || !pg.counts || Object.keys(pg.counts).length === 0) {
      demoBox.textContent = "No submitted participant records in this mode.";
    } else {
      const ul = document.createElement("ul");
      Object.entries(pg.counts).forEach(([k, v]) => {
        const li = document.createElement("li");
        li.textContent = `${k}: ${v}`;
        ul.appendChild(li);
      });
      demoBox.appendChild(ul);
      if (pg.has_suppressed_cells) {
        const note = document.createElement("p");
        note.style.color = "#92400e";
        note.textContent = `Privacy guard: counts below k=${pg.suppression_threshold} are suppressed as '<${pg.suppression_threshold}'.`;
        demoBox.appendChild(note);
      }
    }

    // Tab 2: Participants table
    const ptbody = $("adm-participants-tbody");
    ptbody.innerHTML = "";
    if (!parts.participants || !parts.participants.length) {
      ptbody.innerHTML = `<tr><td colspan="9" style="text-align:center;color:#475569;">No participants recorded in ${mode} mode.</td></tr>`;
    } else {
      parts.participants.forEach((p) => {
        const tr = document.createElement("tr");
        [
          p.participant_id,
          p.participant_group,
          p.study_mode,
          p.status,
          p.consent_decision,
          (p.assigned_scenarios || []).join(", "),
          p.started_at || "-",
          p.submitted_at || "-",
          p.withdrawn ? `YES (${p.withdrawn_at || ""})` : "No",
        ].forEach((val) => {
          const td = document.createElement("td");
          td.textContent = String(val);
          tr.appendChild(td);
        });
        ptbody.appendChild(tr);
      });
    }

    // Tab 3: Questionnaire analysis
    const tbody = $("adm-construct-tbody");
    tbody.innerHTML = "";
    const cStats = st.construct_statistics || {};
    const relMap = st.reliability_cronbach_alpha || {};
    const keys = Object.keys(cStats);
    if (!keys.length) {
      tbody.innerHTML = `<tr><td colspan="11" style="text-align:center;color:#475569;">${st.message}</td></tr>`;
    } else {
      keys.forEach((cc) => {
        const info = cStats[cc];
        const rel = relMap[cc] || {};
        const tr = document.createElement("tr");
        const ci = info.ci_95_low != null ? `[${info.ci_95_low}, ${info.ci_95_high}]` : "-";
        const alphaTxt = rel.alpha != null ? `${rel.alpha} (n=${rel.n_complete})` : (rel.state || rel.status || "-");
        [cc, info.title_en, info.state || "-", info.n, info.missing_or_all_na_participants ?? 0, info.mean ?? "-", info.median ?? "-", info.sd ?? "-", info.iqr ?? "-", ci, alphaTxt].forEach((val) => {
          const td = document.createElement("td");
          td.textContent = String(val);
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
    }

    // Tab 4: AI quality + Expert IR + Khmer Review
    const pj = st.participant_judgments || {};
    const fmtM = (o) => (o && o.mean != null ? `${o.mean} (n=${o.n})` : "N/A");
    $("adm-ai-quality-box").textContent =
      `Recommendation Relevance: ${fmtM(pj.recommendation_relevance)} | Budget Fit: ${fmtM(pj.recommendation_budget_fit)} | ` +
      `Cambodia Realism: ${fmtM(pj.recommendation_cambodia_realism)} | Financial Reserve Clarity: ${fmtM(pj.financial_reserve_clarity)} | ` +
      `Khmer Naturalness: ${fmtM(pj.khmer_naturalness)} | Khmer Clarity: ${fmtM(pj.khmer_clarity)} | ` +
      `Tasks Logged: ${(st.task_usability && st.task_usability.total_attempts) || 0}`;

    const ex = st.expert_ir_evaluation || {};
    $("adm-expert-box").textContent =
      ex.status === "COMPUTED"
        ? `Blinded Expert IR — Experts: ${ex.n_experts} | Judged: ${ex.n_judged ?? ex.n_ratings} | Unjudged: ${ex.n_unjudged ?? 0} | Coverage: ${ex.evaluation_coverage_pct ?? 100}% | Explicit 0 (Irrelevant): ${ex.explicit_irrelevant_zero_count ?? 0} | Precision@5: ${ex.precision_at_5_mean} | NDCG@5: ${ex.ndcg_at_5_mean} | Hit@5: ${ex.hit_at_5_rate} | Pool Recall@5: ${ex.pool_recall_at_5_mean}`
        : `Blinded Expert IR Evaluation: ${ex.state || ex.status || "NOT_EVALUATED"}`;

    const kr = st.khmer_language_review || {};
    $("adm-khmer-box").textContent =
      kr.status === "COMPUTED"
        ? `Khmer Language Specialist Review — Reviews: ${kr.n_reviews} (Reviewers: ${kr.n_reviewers}) | Flags: ${JSON.stringify(kr.issue_flag_counts)}`
        : `Khmer Language Specialist Review: ${kr.state || kr.status || "NOT_EVALUATED"}`;

    // Tab 5: Feedback
    renderFeedbackTable(fb.entries || [], mode);

    // Tab 7: Researcher Configuration Form
    const cm = cfg.researcher_metadata || {};
    const val = cfg.validation || {};
    $("cfg-title-en").value = cm.study_title_en || "";
    $("cfg-title-km").value = cm.study_title_km || "";
    $("cfg-researcher").value = cm.researcher_name || "";
    $("cfg-team").value = cm.research_team_members || "";
    $("cfg-university").value = cm.university_name || "";
    $("cfg-faculty").value = cm.faculty_name || "";
    $("cfg-dept").value = cm.department_name || "";
    $("cfg-program").value = cm.academic_program || "";
    $("cfg-supervisor").value = cm.supervisor_name || "";
    $("cfg-contact").value = cm.contact_info || "";
    $("cfg-year").value = cm.academic_year || "";
    $("cfg-ttl").value = String(cfg.session_ttl_hours || 72);
    $("cfg-approval").value = cm.ethics_review_status || "PENDING_SUPERVISOR_REVIEW";
    $("cfg-approval-ref").value = cm.approval_reference || "";
    $("cfg-retention").value = cm.data_retention_period || "";

    const b = $("cfg-readiness-banner");
    if (val.ready_for_real_mode) {
      b.className = "alert alert-ok";
      b.textContent = `Researcher configuration complete (${val.completeness_pct}%). REAL mode activation requirements satisfied.`;
    } else {
      b.className = "alert alert-warn";
      b.textContent = `REAL mode blocked (${val.completeness_pct}% complete). Missing before REAL activation: ${(val.missing_mandatory_fields || []).join(", ")}`;
    }
  }

  async function downloadExport(fmt) {
    const mode = $("adm-view-mode").value;
    const msg = $("adm-export-msg");
    msg.className = "alert alert-info";
    msg.textContent = `Generating ${fmt.toUpperCase()} export for ${mode} mode...`;
    try {
      const res = await fetch(`/api/v7_7/admin/export/${encodeURIComponent(fmt)}?mode=${encodeURIComponent(mode)}`, {
        headers: { "X-Researcher-Token": adminToken },
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || `HTTP ${res.status}`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const disp = res.headers.get("Content-Disposition") || "";
      const match = disp.match(/filename="([^"]+)"/);
      a.download = match ? match[1] : `smartrobor_v772_${mode.toLowerCase()}.${fmt}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      msg.className = "alert alert-ok";
      msg.textContent = `Export downloaded: ${a.download} (${blob.size} bytes).`;
    } catch (err) {
      msg.className = "alert alert-danger";
      msg.textContent = err.message;
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("button[data-adm-tab]").forEach((btn) => {
      btn.addEventListener("click", () => switchAdminTab(btn.dataset.admTab));
    });

    $("btn-adm-login").addEventListener("click", async () => {
      const msg = $("adm-auth-msg");
      adminToken = $("adm-token-input").value.trim();
      try {
        await loadDashboard();
        $("adm-login-card").classList.add("hidden");
        $("adm-dashboard").classList.remove("hidden");
        msg.classList.add("hidden");
      } catch (err) {
        adminToken = "";
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });

    $("btn-adm-logout").addEventListener("click", () => {
      adminToken = "";
      $("adm-token-input").value = "";
      $("adm-dashboard").classList.add("hidden");
      $("adm-login-card").classList.remove("hidden");
    });

    $("btn-adm-refresh").addEventListener("click", () => loadDashboard());
    $("adm-view-mode").addEventListener("change", () => loadDashboard());
    $("btn-adm-apply-filters").addEventListener("click", () => loadDashboard());
    $("btn-adm-clear-filters").addEventListener("click", () => {
      ["adm-filter-qver", "adm-filter-group", "adm-filter-scenario", "adm-filter-status", "adm-filter-from", "adm-filter-to"].forEach((id) => {
        if ($(id)) $(id).value = "";
      });
      loadDashboard();
    });
    $("btn-fb-filter").addEventListener("click", () => loadFeedbackOnly());

    $("btn-save-config").addEventListener("click", async () => {
      const msg = $("cfg-save-msg");
      try {
        await adminFetch("/api/v7_7/admin/config", "PUT", {
          study_title_en: $("cfg-title-en").value,
          study_title_km: $("cfg-title-km").value,
          researcher_name: $("cfg-researcher").value,
          research_team_members: $("cfg-team").value,
          university_name: $("cfg-university").value,
          faculty_name: $("cfg-faculty").value,
          department_name: $("cfg-dept").value,
          academic_program: $("cfg-program").value,
          supervisor_name: $("cfg-supervisor").value,
          contact_info: $("cfg-contact").value,
          academic_year: $("cfg-year").value,
          session_ttl_hours: Number($("cfg-ttl").value || 72),
          ethics_review_status: $("cfg-approval").value,
          approval_reference: $("cfg-approval-ref").value,
          data_retention_period: $("cfg-retention").value,
          reason: "Updated from researcher dashboard settings",
        });
        msg.className = "alert alert-ok";
        msg.textContent = "Researcher configuration saved and audited.";
        await loadDashboard();
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });

    $("btn-adm-switch-mode").addEventListener("click", async () => {
      const msg = $("adm-mode-msg");
      try {
        const res = await adminFetch("/api/v7_7/admin/mode", "POST", {
          target_mode: $("adm-target-mode").value,
          confirmation_phrase: $("adm-confirm-phrase").value,
          reason: $("adm-mode-reason").value || "Researcher mode transition",
          actor_label: "researcher_dashboard",
        });
        msg.className = "alert alert-ok";
        msg.textContent = `Study mode switched from ${res.previous_mode} to ${res.active_mode}.`;
        await loadDashboard();
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });

    document.querySelectorAll("button[data-export]").forEach((btn) => {
      btn.addEventListener("click", () => downloadExport(btn.dataset.export));
    });

    $("btn-adm-charts").addEventListener("click", async () => {
      const mode = $("adm-view-mode").value;
      const msg = $("adm-export-msg");
      try {
        const res = await adminFetch(`/api/v7_7/admin/charts?mode=${encodeURIComponent(mode)}`, "POST");
        msg.className = "alert alert-ok";
        msg.textContent = `Charts status (${mode}): ${res.status} — files: ${Object.keys(res.charts || {}).join(", ")}`;
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });
  });
})();
