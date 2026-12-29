/* SmartRobor AI V7.7.2 — Bilingual 14-Screen Participant Portal & Session Recovery (Strict CSP Safe, Zero Preselected Ratings) */
(function () {
  "use strict";

  const SESSION_STORAGE_KEY = "smartrobor_eval_session_v772";
  let autosaveTimer = null;

  function parseOptionalInt(raw, minVal, maxVal) {
    // Strictly prevents Number("") === 0 bug! Returns null for "", "NA", null, undefined.
    if (raw === null || raw === undefined) return null;
    const s = String(raw).trim();
    if (s === "" || s.toUpperCase() === "NA" || s.toUpperCase() === "UNANSWERED") return null;
    if (!/^-?\d+$/.test(s)) return null;
    const n = Number(s);
    if (n < minVal || n > maxVal) return null;
    return n;
  }

  function parseOptionalChoice(raw) {
    if (raw === null || raw === undefined) return null;
    const s = String(raw).trim().toLowerCase();
    return s === "yes" || s === "no" || s === "unsure" ? s : null;
  }

  const state = {
    lang: "km",
    step: 1,
    study: null,
    questionnaire: null,
    allScenarios: [],
    assignedScenarios: [],
    sessionId: null,
    participantId: null,
    resumeToken: null,
    withdrawalCode: null,
    secretsRevealed: false,
    consented: false,
    submitted: false,
    draftVersion: 0,
    likertAnswers: {},
    openFeedback: {},
    completedScenarios: {},
    taskStartTs: {},
    lastRecommendations: [],
    lastFinancialSummary: "",
    expertPool: null,
  };

  const I18N = {
    km: {
      hdrTitle: "SmartRobor AI — ការវាយតម្លៃដោយអ្នកប្រើប្រាស់",
      s1Title: "សូមស្វាគមន៍មកកាន់ការវាយតម្លៃ SmartRobor AI",
      s1Privacy: "ភាពឯកជនបែបអនាមិកក្លែងកាយ (Pseudonymous)៖ ប្រព័ន្ធមិនប្រមូលឈ្មោះ លេខទូរស័ព្ទ អ៊ីមែល ឬអត្តសញ្ញាណប័ណ្ណទេ។ ការកត់ត្រាអត្ថបទសន្ទនាត្រូវបានបិទជាលំនាំដើម។",
      s2Proto: "ការបញ្ជាក់សំខាន់៖ SmartRobor AI ជាប្រព័ន្ធគំរូស្រាវជ្រាវសិក្សា។ តួលេខហិរញ្ញវត្ថុជាការប៉ាន់ស្មានសាកល្បង ការព្យាករប្រាក់ចំណេញ ML ត្រូវបានបិទ និងមិនជំនួសទីប្រឹក្សាហិរញ្ញវត្ថុទេ។",
      s3Intro: "សូមអាន និងធីកប្រអប់ទាំង ៤ ខាងក្រោមដោយស្ម័គ្រចិត្តមុនពេលបន្ត។ គ្មានចម្លើយណាមួយត្រូវបានរក្សាទុកមុនការយល់ព្រមទេ។",
      s4Intro: "សូមរក្សាទុកលេខសម្គាល់អ្នកចូលរួម លេខកូដបន្តការវាយតម្លៃ និងលេខកូដដកខ្លួនផ្ទាល់ខ្លួនរបស់អ្នកឥឡូវនេះ មុននឹងបន្តទៅជំហានបន្ទាប់។",
      s4Rights: "សិទ្ធិដកខ្លួន៖ អ្នកអាចដកខ្លួនចេញពីការស្រាវជ្រាវបានគ្រប់ពេល (ទាំងមិនទាន់បញ្ជូន ឬបញ្ជូនរួច) ដោយប្រើលេខសម្គាល់ និងលេខកូដដកខ្លួននេះ។ ចម្លើយរបស់អ្នកនឹងត្រូវលុបចេញពីទិន្នន័យសកម្ម ប៉ុន្តែរបាយការណ៍សង្ខេបដែលបានបោះពុម្ពរួចមិនអាចកែប្រែថយក្រោយបានទេ។",
      s5Note: "ព័ត៌មានទាំងនេះមិនតម្រូវឱ្យបំពេញជាកាតព្វកិច្ចទេ អ្នកអាចជ្រើសរើស «មិនបញ្ជាក់» សម្រាប់សំណួរណាមួយក៏បាន។",
      btnStart: "ចាប់ផ្តើមការវាយតម្លៃ",
      btnResume: "បន្តការវាយតម្លៃពីមុន",
      btnInfo: "ព័ត៌មានអំពីការស្រាវជ្រាវ",
      btnWithdraw: "ដកខ្លួនចេញពីការស្រាវជ្រាវ",
    },
    en: {
      hdrTitle: "SmartRobor AI — Controlled Human Evaluation",
      s1Title: "Welcome to the SmartRobor AI Evaluation Study",
      s1Privacy: "Pseudonymous Participation: No name, phone number, email, or national ID is collected. Optional chat transcript recording is OFF by default.",
      s2Proto: "Academic Prototype Notice: SmartRobor AI is a university research prototype using simulated financial estimates. Startup profitability ML prediction is disabled and outputs do not guarantee profit.",
      s3Intro: "Please read and voluntarily check all 4 mandatory consent boxes below before proceeding. Zero evaluation data is stored before you provide consent.",
      s4Intro: "Save your pseudonymous Participant ID, private Resume Credential (to continue later), and private Withdrawal Code (to delete your responses) now before continuing.",
      s4Rights: "Withdrawal Rights: You may withdraw an incomplete or completed evaluation at any time using your Participant ID and Withdrawal Code. Individual responses are deleted from active study statistics and exports; previously published irreversible aggregate summaries cannot be retroactively altered.",
      s5Note: "All background fields are optional. You may choose 'Prefer not to say' for any item.",
      btnStart: "Start Evaluation",
      btnResume: "Continue Previous Evaluation",
      btnInfo: "Research Information",
      btnWithdraw: "Withdraw Participation",
    },
  };

  function $(id) { return document.getElementById(id); }

  function setSavePill(cls, text) {
    const el = $("draft-status");
    if (!el) return;
    el.className = `save-pill ${cls || ""}`.trim();
    el.textContent = text;
  }

  function persistBrowserSession() {
    // Store ONLY in sessionStorage (tab-scoped, cleared on browser close / shared-device exit)
    if (!state.sessionId || !state.resumeToken) return;
    try {
      sessionStorage.setItem(
        SESSION_STORAGE_KEY,
        JSON.stringify({
          sessionId: state.sessionId,
          participantId: state.participantId,
          resumeToken: state.resumeToken,
          lang: state.lang,
        })
      );
    } catch (_e) { /* ignore private mode quota */ }
  }

  function clearBrowserSession() {
    try { sessionStorage.removeItem(SESSION_STORAGE_KEY); } catch (_e) { /* ignore */ }
  }

  async function apiJson(url, method, body) {
    const opts = { method: method || "GET", headers: { "Content-Type": "application/json" } };
    if (body !== undefined) opts.body = JSON.stringify(body);
    const res = await fetch(url, opts);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || `HTTP ${res.status}`);
      err.status = res.status;
      throw err;
    }
    return data;
  }

  function applyLanguage(lang) {
    state.lang = lang === "en" ? "en" : "km";
    document.documentElement.lang = state.lang;
    $("btn-lang-km").classList.toggle("active", state.lang === "km");
    $("btn-lang-en").classList.toggle("active", state.lang === "en");
    const t = I18N[state.lang];
    $("hdr-title").textContent = t.hdrTitle;
    $("s1-title").textContent = t.s1Title;
    $("s1-privacy-note").textContent = t.s1Privacy;
    $("s2-prototype-warn").textContent = t.s2Proto;
    $("s3-intro").textContent = t.s3Intro;
    $("s4-intro").textContent = t.s4Intro;
    $("s4-withdrawal-rights").textContent = t.s4Rights;
    $("s5-note").textContent = t.s5Note;
    $("btn-start-new").textContent = t.btnStart;
    $("btn-toggle-resume").textContent = t.btnResume;
    $("btn-view-info-only").textContent = t.btnInfo;
    $("btn-goto-withdraw").textContent = t.btnWithdraw;

    if (state.study) {
      const m = state.study.researcher_metadata || {};
      $("s1-study-title").textContent = state.lang === "km" ? (m.study_title_km || state.study.title_km) : (m.study_title_en || state.study.title_en);
      $("s1-desc").textContent = state.lang === "km" ? (m.research_purpose_km || "") : (m.research_purpose_en || "");
      $("s1-k1-v").textContent = state.lang === "km" ? (m.expected_duration_km || "១០–២០ នាទី") : (m.expected_duration_en || "10–20 min");
    }
    renderResearchInfo();
    renderAssignedPreview();
    renderActiveScenarioCard();
    renderQuestionnaire();
    renderOpenFeedback();
    renderKhmerCriteria();
    updateStepHeader();
    if (state.consented && !state.submitted) scheduleAutosave();
  }

  function updateStepHeader() {
    $("step-indicator").textContent = state.lang === "km" ? `ជំហាន ${state.step} / 14` : `Step ${state.step} of 14`;
    $("progress-fill").style.width = `${Math.round((state.step / 14) * 100)}%`;
  }

  function goToStep(stepNum, skipAutosave) {
    const clamped = Math.max(1, Math.min(14, stepNum));
    if (clamped >= 4 && !state.consented && clamped !== 14) return;
    state.step = clamped;
    document.querySelectorAll(".step-panel").forEach((el) => {
      el.classList.toggle("active", Number(el.dataset.step) === clamped);
    });
    updateStepHeader();
    if (clamped === 8) renderLiveRecCards();
    if (clamped === 9) renderLiveFinSummary();
    if (!skipAutosave && state.consented && !state.submitted && clamped >= 4 && clamped <= 13) {
      scheduleAutosave();
    }
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function switchView(viewName) {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.view === viewName));
    document.querySelectorAll(".view-panel").forEach((p) => p.classList.toggle("active", p.id === `view-${viewName}`));
  }

  function renderResearchInfo() {
    if (!state.study) return;
    const m = state.study.researcher_metadata || {};
    const box = $("research-info-box");
    box.innerHTML = "";
    const pending = state.lang === "km" ? "កំពុងរង់ចាំការបញ្ជាក់" : "Pending confirmation";
    const rows = [
      ["Study Title", state.lang === "km" ? (m.study_title_km || state.study.title_km) : (m.study_title_en || state.study.title_en)],
      ["University", m.university_name || pending],
      ["Research Fields / Program", m.academic_program || m.research_fields || pending],
      ["Faculty / Department", [m.faculty_name, m.department_name].filter(Boolean).join(" — ") || pending],
      ["Researcher", m.researcher_name || pending],
      ["Thesis Supervisor", m.supervisor_name || pending],
      ["Academic Contact", m.contact_info || pending],
      ["Academic Year", m.academic_year || pending],
      ["Approval Status", m.ethics_review_status || "PENDING_SUPERVISOR_REVIEW"],
      ["Expected Duration", state.lang === "km" ? (m.expected_duration_km || "១០–២០ នាទី") : (m.expected_duration_en || "10–20 minutes")],
      ["Data Retention", m.data_retention_period || ""],
      ["Confidentiality", state.lang === "km" ? (m.data_retention_policy_km || "") : (m.data_retention_policy_en || "")],
    ];
    rows.forEach(([k, v]) => {
      const p = document.createElement("p");
      p.style.margin = "4px 0";
      const b = document.createElement("strong");
      b.textContent = `${k}: `;
      p.appendChild(b);
      p.appendChild(document.createTextNode(String(v)));
      box.appendChild(p);
    });
  }

  function updateReceiptDisplay() {
    $("rcpt-pid").textContent = state.participantId || "-";
    if (state.secretsRevealed) {
      $("rcpt-resume").textContent = state.resumeToken || "(Hidden)";
      $("rcpt-wcode").textContent = state.withdrawalCode || "(Saved when session started)";
    } else {
      $("rcpt-resume").textContent = state.resumeToken ? "RSM-••••••••••••" : "-";
      $("rcpt-wcode").textContent = state.withdrawalCode ? "WDR-••••-••••-••••" : "(Only shown in original session)";
    }
  }

  function downloadReceiptFile() {
    const lines = [
      "SmartRobor AI V7.7.2 — Private Participation Receipt",
      "====================================================",
      `Study Code:            ${state.study ? state.study.study_id : "STUDY-SMARTROBOR-V77"}`,
      `Evaluation Mode:       ${state.study ? state.study.active_mode : "TEST"}`,
      `Participant ID:        ${state.participantId || ""}`,
      `Session ID:            ${state.sessionId || ""}`,
      `Resume Credential:     ${state.resumeToken || ""}`,
      `Withdrawal Code:       ${state.withdrawalCode || "(Only available in original session)"}`,
      `Saved At (Local):      ${new Date().toISOString()}`,
      "",
      "KEEP THIS FILE PRIVATE.",
      "- Use Participant ID + Resume Credential to continue an incomplete evaluation.",
      "- Use Participant ID + Withdrawal Code to permanently delete your responses.",
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `SmartRobor_Receipt_${state.participantId || "session"}.txt`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    $("rcpt-feedback").textContent = "Private participation receipt downloaded.";
  }

  function renderAssignedPreview() {
    const box = $("s6-assigned-preview");
    if (!box) return;
    box.innerHTML = "";
    const list = state.assignedScenarios.length ? state.assignedScenarios : state.allScenarios.slice(0, 3);
    list.forEach((sc, idx) => {
      const div = document.createElement("div");
      div.className = "scenario-box";
      const h = document.createElement("strong");
      h.textContent = `${idx + 1}. [${sc.scenario_code}] ${state.lang === "km" ? sc.title_km : sc.title_en}`;
      const p = document.createElement("p");
      p.style.margin = "4px 0 0 0";
      p.textContent = state.lang === "km" ? sc.context_km : sc.context_en;
      div.appendChild(h);
      div.appendChild(p);
      box.appendChild(div);
    });

    const sel = $("sel-active-scenario");
    if (sel) {
      const prev = sel.value;
      sel.innerHTML = "";
      list.forEach((sc) => {
        const opt = document.createElement("option");
        opt.value = sc.scenario_code;
        opt.textContent = `${sc.scenario_code} — ${state.lang === "km" ? sc.title_km : sc.title_en}`;
        sel.appendChild(opt);
      });
      if (prev && list.some((s) => s.scenario_code === prev)) sel.value = prev;
    }
    updateTaskProgressPill();
  }

  function updateTaskProgressPill() {
    const total = state.assignedScenarios.length || 3;
    const done = Object.keys(state.completedScenarios).length;
    if ($("task-progress-pill")) $("task-progress-pill").textContent = `Tasks Recorded: ${done} / ${total}`;
  }

  function getActiveScenario() {
    const code = $("sel-active-scenario") ? $("sel-active-scenario").value : "";
    return (
      state.assignedScenarios.find((s) => s.scenario_code === code) ||
      state.allScenarios.find((s) => s.scenario_code === code) ||
      state.assignedScenarios[0] ||
      state.allScenarios[0] ||
      null
    );
  }

  function renderActiveScenarioCard() {
    const card = $("active-scenario-card");
    const sc = getActiveScenario();
    if (!card || !sc) return;
    card.innerHTML = "";
    const title = document.createElement("strong");
    title.textContent = `[${sc.scenario_code}] ${state.lang === "km" ? sc.title_km : sc.title_en}`;
    const ctx = document.createElement("p");
    ctx.style.margin = "6px 0";
    ctx.textContent = state.lang === "km" ? sc.context_km : sc.context_en;
    const ul = document.createElement("ol");
    ul.style.margin = "6px 0 0 18px";
    ul.style.padding = "0";
    const steps = state.lang === "km" ? sc.task_steps_km : sc.task_steps_en;
    (steps || []).forEach((st) => {
      const li = document.createElement("li");
      li.textContent = st;
      ul.appendChild(li);
    });
    card.appendChild(title);
    card.appendChild(ctx);
    card.appendChild(ul);
    if (!state.taskStartTs[sc.scenario_code]) state.taskStartTs[sc.scenario_code] = Date.now();
  }

  function renderLiveRecCards() {
    const box = $("live-rec-cards");
    if (!box) return;
    box.innerHTML = "";
    if (!state.lastRecommendations.length) {
      const p = document.createElement("div");
      p.className = "alert alert-info";
      p.textContent = "Rate the business recommendations you saw in the AI Testing Workspace (Screen 07).";
      box.appendChild(p);
      return;
    }
    state.lastRecommendations.slice(0, 5).forEach((rec, i) => {
      const card = document.createElement("div");
      card.className = "rec-card";
      const name = rec.name_km ? `${rec.name_km} (${rec.name_en || rec.business_id})` : (rec.name_en || rec.business_id || `Option ${i + 1}`);
      const cap = rec.required_capital_usd != null ? `$${rec.required_capital_usd}` : "See chat summary";
      card.innerHTML = "";
      const h = document.createElement("strong");
      h.textContent = `#${i + 1} ${name}`;
      const meta = document.createElement("div");
      meta.style.fontSize = "0.85rem";
      meta.style.color = "var(--muted)";
      meta.textContent = `Est. Capital: ${cap} | Evidence: ${rec.evidence_quality || "Simulated estimate — verify locally"}`;
      card.appendChild(h);
      card.appendChild(meta);
      box.appendChild(card);
    });
  }

  function renderLiveFinSummary() {
    const box = $("live-fin-summary");
    if (!box) return;
    box.textContent =
      state.lastFinancialSummary ||
      "Evaluate how clearly SmartRobor AI separated total budget, emergency reserve, available capital, currency (USD/KHR), and simulated startup cost disclaimers.";
  }

  function getLikertCounts() {
    const allItems = [];
    if (state.questionnaire && state.questionnaire.sections) {
      state.questionnaire.sections.forEach((s) => s.questions.forEach((q) => allItems.push(q.item_code)));
    }
    const total = allItems.length || (state.questionnaire ? state.questionnaire.likert_item_count : 31);
    let answeredNum = 0;
    let naCount = 0;
    let unansweredCount = 0;
    allItems.forEach((ic) => {
      const v = state.likertAnswers[ic];
      if (v === "NA") naCount += 1;
      else if (typeof v === "number" && v >= 1 && v <= 5) answeredNum += 1;
      else unansweredCount += 1;
    });
    return { total, answeredNum, naCount, unansweredCount };
  }

  function updateQuestionnaireProgress() {
    const c = getLikertCounts();
    if ($("q-progress-pill")) {
      $("q-progress-pill").textContent = state.lang === "km"
        ? `បានឆ្លើយ៖ ${c.answeredNum} / ${c.total}`
        : `Answered: ${c.answeredNum} / ${c.total}`;
    }
    if ($("q-na-pill")) {
      $("q-na-pill").textContent = state.lang === "km" ? `មិនពាក់ព័ន្ធ (NA)៖ ${c.naCount}` : `NA: ${c.naCount}`;
    }
    if ($("q-unanswered-pill")) {
      $("q-unanswered-pill").textContent = state.lang === "km" ? `មិនទាន់ឆ្លើយ៖ ${c.unansweredCount}` : `Unanswered: ${c.unansweredCount}`;
    }
  }

  function renderQuestionnaire() {
    if (!state.questionnaire) return;
    const container = $("questionnaire-all");
    if (!container) return;
    container.innerHTML = "";

    const scale = state.questionnaire.likert_scale || [];
    state.questionnaire.sections.forEach((sec) => {
      const h3 = document.createElement("h3");
      h3.textContent = state.lang === "km" ? sec.title_km : `Section ${sec.section_code} (${sec.construct_code}): ${sec.title_en}`;
      container.appendChild(h3);

      sec.questions.forEach((q) => {
        const wrap = document.createElement("div");
        wrap.className = "likert-item";

        const head = document.createElement("div");
        head.className = "likert-head";
        const qt = document.createElement("div");
        qt.className = "likert-q";
        qt.textContent = `${q.item_code}: ${state.lang === "km" ? q.text_km : q.text_en}`;

        const clearBtn = document.createElement("button");
        clearBtn.type = "button";
        clearBtn.className = "btn-clear-q";
        clearBtn.dataset.clearItem = q.item_code;
        clearBtn.textContent = state.lang === "km" ? "សម្អាត / Clear" : "Clear";
        clearBtn.disabled = state.likertAnswers[q.item_code] === undefined;

        head.appendChild(qt);
        head.appendChild(clearBtn);
        wrap.appendChild(head);

        const opts = document.createElement("div");
        opts.className = "likert-options";
        scale.forEach((opt) => {
          const codeVal = opt.code;
          const lbl = document.createElement("label");
          lbl.className = "likert-opt";
          const current = state.likertAnswers[q.item_code];
          const isChecked = (codeVal === "NA" && current === "NA") || (typeof current === "number" && String(current) === codeVal);
          if (isChecked) lbl.classList.add("selected");

          const inp = document.createElement("input");
          inp.type = "radio";
          inp.name = `q_${q.item_code}`;
          inp.value = codeVal;
          inp.checked = isChecked;
          inp.addEventListener("change", () => {
            state.likertAnswers[q.item_code] = codeVal === "NA" ? "NA" : Number(codeVal);
            opts.querySelectorAll(".likert-opt").forEach((el) => el.classList.remove("selected"));
            lbl.classList.add("selected");
            clearBtn.disabled = false;
            updateQuestionnaireProgress();
            scheduleAutosave();
          });

          const spanNum = document.createElement("strong");
          spanNum.textContent = codeVal;
          const spanTxt = document.createElement("span");
          spanTxt.textContent = state.lang === "km" ? opt.label_km : opt.label_en;

          lbl.appendChild(inp);
          lbl.appendChild(spanNum);
          lbl.appendChild(spanTxt);
          opts.appendChild(lbl);
        });

        clearBtn.addEventListener("click", () => {
          delete state.likertAnswers[q.item_code];
          opts.querySelectorAll("input[type='radio']").forEach((r) => { r.checked = false; });
          opts.querySelectorAll(".likert-opt").forEach((el) => el.classList.remove("selected"));
          clearBtn.disabled = true;
          updateQuestionnaireProgress();
          scheduleAutosave();
        });

        wrap.appendChild(opts);
        container.appendChild(wrap);
      });
    });
    updateQuestionnaireProgress();
  }

  function renderOpenFeedback() {
    if (!state.questionnaire) return;
    const box = $("open-feedback-container");
    if (!box) return;
    box.innerHTML = "";
    (state.questionnaire.open_feedback_questions || []).forEach((fb) => {
      const div = document.createElement("div");
      div.className = "field";
      const lbl = document.createElement("label");
      lbl.htmlFor = `fb_${fb.code}`;
      lbl.textContent = `${fb.code}: ${state.lang === "km" ? fb.prompt_km : fb.prompt_en}`;
      const ta = document.createElement("textarea");
      ta.id = `fb_${fb.code}`;
      ta.value = state.openFeedback[fb.code] || "";
      ta.addEventListener("input", () => {
        state.openFeedback[fb.code] = ta.value;
        scheduleAutosave();
      });
      div.appendChild(lbl);
      div.appendChild(ta);
      box.appendChild(div);
    });
  }

  function renderKhmerCriteria() {
    if (!state.questionnaire) return;
    const cBox = $("khmer-criteria-container");
    const fBox = $("khmer-flags-container");
    if (!cBox || !fBox) return;
    // Preserve any already-selected values across language toggle (while staying unselected initially!)
    const prevVals = {};
    (state.questionnaire.khmer_review_criteria || []).forEach((c) => {
      const existing = $(`kh_crit_${c.code}`);
      if (existing) prevVals[c.code] = existing.value;
    });
    const prevFlags = new Set();
    document.querySelectorAll(".kh-flag-chk:checked").forEach((el) => prevFlags.add(el.value));

    cBox.innerHTML = "";
    fBox.innerHTML = "";
    (state.questionnaire.khmer_review_criteria || []).forEach((c) => {
      const div = document.createElement("div");
      div.className = "field";
      const lbl = document.createElement("label");
      lbl.htmlFor = `kh_crit_${c.code}`;
      lbl.textContent = `${c.code}: ${state.lang === "km" ? c.label_km : c.label_en}`;
      const sel = document.createElement("select");
      sel.id = `kh_crit_${c.code}`;
      sel.className = "kh-crit-sel";
      [
        ["", "សូមជ្រើសរើស / Please select"],
        ["5", "5 - Excellent / ល្អប្រសើរ"],
        ["4", "4 - Good / ល្អ"],
        ["3", "3 - Acceptable / អាចទទួលយកបាន"],
        ["2", "2 - Needs Improvement / ត្រូវកែលម្អ"],
        ["1", "1 - Poor / ខ្សោយ"],
        ["NA", "Not Applicable / មិនពាក់ព័ន្ធ"],
      ].forEach(([v, tx]) => {
        const o = document.createElement("option");
        o.value = v;
        o.textContent = tx;
        if (prevVals[c.code] !== undefined ? prevVals[c.code] === v : v === "") o.selected = true;
        sel.appendChild(o);
      });
      div.appendChild(lbl);
      div.appendChild(sel);
      cBox.appendChild(div);
    });

    (state.questionnaire.khmer_issue_flags || []).forEach((f) => {
      const lbl = document.createElement("label");
      lbl.className = "checkbox-row";
      const inp = document.createElement("input");
      inp.type = "checkbox";
      inp.value = f.code;
      inp.className = "kh-flag-chk";
      inp.checked = prevFlags.has(f.code);
      const sp = document.createElement("span");
      sp.textContent = state.lang === "km" ? `${f.label_km} (${f.label_en})` : f.label_en;
      lbl.appendChild(inp);
      lbl.appendChild(sp);
      fBox.appendChild(lbl);
    });
  }

  function collectDraftPayload() {
    return {
      likertAnswers: state.likertAnswers,
      openFeedback: state.openFeedback,
      ratings: {
        rec_rel: $("rec-rel").value,
        rec_bud: $("rec-bud").value,
        rec_real: $("rec-real").value,
        rec_exp: $("rec-exp").value,
        rec_unrealistic: $("rec-unrealistic").checked,
        rec_notes: $("rec-notes").value,
        fin_res: $("fin-res").value,
        fin_cost: $("fin-cost").value,
        fin_risk: $("fin-risk").value,
        fin_sim_choice: $("fin-sim-choice").value,
        fin_notes: $("fin-notes").value,
        conv_kh: $("conv-kh").value,
        conv_clr: $("conv-clr").value,
        conv_grm: $("conv-grm").value,
        conv_voc: $("conv-voc").value,
        conv_int: $("conv-int").value,
        conv_spd: $("conv-spd").value,
        conv_notes: $("conv-notes").value,
      },
    };
  }

  function applyDraftPayload(payload) {
    if (!payload) return;
    state.likertAnswers = payload.likertAnswers || {};
    state.openFeedback = payload.openFeedback || {};
    const rt = payload.ratings || {};
    const setVal = (id, v) => { if (v !== undefined && v !== null && $(id)) $(id).value = String(v); };
    setVal("rec-rel", rt.rec_rel); setVal("rec-bud", rt.rec_bud); setVal("rec-real", rt.rec_real); setVal("rec-exp", rt.rec_exp);
    if (rt.rec_unrealistic !== undefined) $("rec-unrealistic").checked = Boolean(rt.rec_unrealistic);
    setVal("rec-notes", rt.rec_notes);
    setVal("fin-res", rt.fin_res); setVal("fin-cost", rt.fin_cost); setVal("fin-risk", rt.fin_risk);
    if (rt.fin_sim_choice !== undefined) setVal("fin-sim-choice", rt.fin_sim_choice);
    setVal("fin-notes", rt.fin_notes);
    setVal("conv-kh", rt.conv_kh); setVal("conv-clr", rt.conv_clr); setVal("conv-grm", rt.conv_grm);
    setVal("conv-voc", rt.conv_voc); setVal("conv-int", rt.conv_int); setVal("conv-spd", rt.conv_spd);
    setVal("conv-notes", rt.conv_notes);
    renderQuestionnaire();
    renderOpenFeedback();
  }

  function scheduleAutosave() {
    if (!state.consented || state.submitted || !state.sessionId || !state.resumeToken) return;
    setSavePill("unsaved", "Unsaved changes...");
    if (autosaveTimer) clearTimeout(autosaveTimer);
    autosaveTimer = setTimeout(() => { saveDraftNow(0); }, 650);
  }

  async function saveDraftNow(retryCount) {
    if (!state.consented || state.submitted || !state.sessionId || !state.resumeToken) return;
    setSavePill("", "Saving...");
    try {
      const res = await apiJson("/api/v7_7/draft", "POST", {
        session_id: state.sessionId,
        resume_token: state.resumeToken,
        current_step: state.step,
        expected_draft_version: state.draftVersion,
        preferred_language: state.lang,
        draft_payload: collectDraftPayload(),
      });
      state.draftVersion = res.draft_version;
      const hhmmss = new Date().toTimeString().slice(0, 8);
      setSavePill("saved", `Saved ${hhmmss}`);
    } catch (err) {
      if (err.status === 409) {
        setSavePill("error", "Conflict in another tab — please resume to sync");
      } else if ((retryCount || 0) < 2) {
        setTimeout(() => saveDraftNow((retryCount || 0) + 1), 1200);
      } else {
        setSavePill("error", "Save failed — click Save Progress to retry");
      }
    }
  }

  async function hydrateFromResume(res, providedToken) {
    state.sessionId = res.session_id;
    state.participantId = res.participant_id;
    state.resumeToken = providedToken;
    state.consented = Boolean(res.consented);
    state.submitted = Boolean(res.is_submitted_readonly);
    state.draftVersion = Number(res.draft_version || 0);
    state.assignedScenarios = res.assigned_scenarios || [];
    state.completedScenarios = {};
    (res.task_attempts || []).forEach((t) => { state.completedScenarios[t.scenario_code] = t.outcome; });

    const prof = res.profile || {};
    if (prof.participant_group) $("prof-group").value = prof.participant_group;
    if (prof.age_group) $("prof-age").value = prof.age_group;
    if (prof.province_group) $("prof-province").value = prof.province_group;
    if (prof.education_level) $("prof-edu").value = prof.education_level;
    if (prof.business_experience) $("prof-exp").value = prof.business_experience;
    if (prof.ai_familiarity) $("prof-ai").value = prof.ai_familiarity;

    $("session-badge").textContent = `ID: ${state.participantId}`;
    $("btn-shared-exit").classList.remove("hidden");
    persistBrowserSession();
    applyLanguage(res.preferred_language || state.lang);
    applyDraftPayload(res.draft_payload);
    updateReceiptDisplay();
    renderAssignedPreview();
    renderActiveScenarioCard();

    if (state.submitted) {
      $("thank-you-box").textContent = "This evaluation has already been submitted (read-only). Submitted responses cannot be modified.";
      $("final-pid").textContent = state.participantId;
      $("final-wcode").textContent = state.withdrawalCode || "(Use your saved private receipt)";
      goToStep(14, true);
      setSavePill("saved", "Submitted (Read-Only)");
    } else if (state.consented) {
      goToStep(Math.max(4, Math.min(13, Number(res.current_step || 4))), true);
      setSavePill("saved", "Session Restored");
    } else {
      goToStep(2, true);
    }
  }

  function sharedDeviceExit() {
    clearBrowserSession();
    state.sessionId = null;
    state.participantId = null;
    state.resumeToken = null;
    state.withdrawalCode = null;
    state.secretsRevealed = false;
    state.consented = false;
    state.submitted = false;
    state.draftVersion = 0;
    state.likertAnswers = {};
    state.openFeedback = {};
    state.completedScenarios = {};
    state.lastRecommendations = [];
    state.lastFinancialSummary = "";
    $("session-badge").textContent = "Session: Cleared";
    $("btn-shared-exit").classList.add("hidden");
    $("eval-chat-log").innerHTML = "";
    $("rcpt-pid").textContent = "-";
    $("rcpt-resume").textContent = "-";
    $("rcpt-wcode").textContent = "-";
    ["task-outcome", "task-understood", "rec-rel", "rec-bud", "rec-real", "rec-exp", "fin-res", "fin-cost", "fin-risk", "fin-sim-choice", "conv-kh", "conv-clr", "conv-grm", "conv-voc", "conv-int", "conv-spd"].forEach((id) => {
      if ($(id)) $(id).value = "";
    });
    if ($("rec-unrealistic")) $("rec-unrealistic").checked = false;
    setSavePill("", "Cleared");
    renderQuestionnaire();
    renderOpenFeedback();
    goToStep(1, true);
  }

  function appendChatBubble(role, text) {
    const log = $("eval-chat-log");
    const div = document.createElement("div");
    div.className = `chat-bubble ${role}`;
    div.textContent = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  function populateScenarioSelects() {
    ["exp-scenario", "kh-scenario"].forEach((id) => {
      const sel = $(id);
      if (!sel) return;
      sel.innerHTML = "";
      state.allScenarios.forEach((sc) => {
        const o = document.createElement("option");
        o.value = sc.scenario_code;
        o.textContent = `${sc.scenario_code} — ${sc.title_en}`;
        sel.appendChild(o);
      });
    });
  }

  async function saveTaskAttemptWithOutcome(outcomeOverride, notePrefix) {
    const sc = getActiveScenario();
    if (!sc || !state.consented) return;
    const outcome = outcomeOverride || $("task-outcome").value;
    if (!outcome) {
      $("task-saved-badge").textContent = state.lang === "km"
        ? "សូមជ្រើសរើសលទ្ធផលភារកិច្ចជាមុនសិន។ / Please select a task outcome first."
        : "Please select a task outcome before saving.";
      return;
    }
    const startMs = state.taskStartTs[sc.scenario_code] || Date.now();
    const elapsedSec = Math.max(1, Math.round((Date.now() - startMs) / 1000));
    $("task-outcome").value = outcome;
    const rawComments = $("task-comments").value.trim();
    const comments = notePrefix ? `${notePrefix}${rawComments ? ": " + rawComments : ""}` : rawComments;
    const understoodVal = $("task-understood").value || "unanswered";
    const res = await apiJson("/api/v7_7/tasks/attempt", "POST", {
      session_id: state.sessionId,
      resume_token: state.resumeToken,
      scenario_code: sc.scenario_code,
      action: "complete",
      outcome,
      completion_time_sec: elapsedSec,
      error_count: Number($("task-errors").value || 0),
      assistance_requested: $("task-assist").checked,
      system_understood_input: understoodVal,
      comments,
    });
    state.completedScenarios[sc.scenario_code] = res.outcome;
    updateTaskProgressPill();
    $("task-saved-badge").textContent = `Saved (${sc.scenario_code}: ${res.outcome}, ${res.completion_time_sec}s)`;
  }

  async function init() {
    try {
      const [study, questionnaire, scResp] = await Promise.all([
        apiJson("/api/v7_7/study"),
        apiJson("/api/v7_7/questionnaire"),
        apiJson("/api/v7_7/scenarios"),
      ]);
      state.study = study;
      state.questionnaire = questionnaire;
      state.allScenarios = scResp.scenarios || [];

      const badge = $("hdr-mode-badge");
      badge.textContent = `MODE: ${study.active_mode}`;
      badge.className = `mode-badge mode-${study.active_mode}`;
      $("banner-mode-title").textContent = `Evaluation Mode: ${study.active_mode} — `;
      $("banner-mode-text").textContent =
        study.active_mode === "REAL"
          ? "Real thesis human evaluation is active."
          : `${study.active_mode} mode is active. Records collected in ${study.active_mode} mode are strictly isolated from REAL study statistics.`;

      populateScenarioSelects();
      applyLanguage("km");

      // Automatic refresh recovery using tab-scoped sessionStorage
      const savedRaw = sessionStorage.getItem(SESSION_STORAGE_KEY);
      if (savedRaw) {
        try {
          const saved = JSON.parse(savedRaw);
          if (saved.sessionId && saved.resumeToken) {
            const resumed = await apiJson("/api/v7_7/session/resume", "POST", {
              session_id: saved.sessionId,
              resume_token: saved.resumeToken,
            });
            await hydrateFromResume(resumed, saved.resumeToken);
          }
        } catch (_e) {
          clearBrowserSession();
        }
      }
    } catch (err) {
      $("banner-mode-text").textContent = `Initialization error: ${err.message}`;
    }

    // Header & navigation bindings
    $("btn-lang-km").addEventListener("click", () => applyLanguage("km"));
    $("btn-lang-en").addEventListener("click", () => applyLanguage("en"));
    $("btn-shared-exit").addEventListener("click", sharedDeviceExit);
    $("btn-final-exit").addEventListener("click", sharedDeviceExit);

    document.querySelectorAll(".tab-btn").forEach((btn) => btn.addEventListener("click", () => switchView(btn.dataset.view)));
    document.querySelectorAll(".btn-prev").forEach((b) => b.addEventListener("click", () => goToStep(state.step - 1)));
    document.querySelectorAll(".btn-next").forEach((b) => b.addEventListener("click", () => goToStep(state.step + 1)));
    document.querySelectorAll("button[data-jump]").forEach((b) => b.addEventListener("click", () => goToStep(Number(b.dataset.jump))));

    // Screen 01 actions
    $("btn-start-new").addEventListener("click", async () => {
      const devClass = window.innerWidth <= 520 ? "mobile" : window.innerWidth <= 900 ? "tablet" : "desktop";
      const res = await apiJson("/api/v7_7/session/start", "POST", {
        preferred_language: state.lang,
        role_hint: "university_student",
        device_class: devClass,
      });
      state.sessionId = res.session_id;
      state.participantId = res.participant_id;
      state.resumeToken = res.resume_token;
      state.withdrawalCode = res.withdrawal_code;
      state.secretsRevealed = true;
      state.consented = false;
      state.submitted = false;
      state.draftVersion = 0;
      state.assignedScenarios = res.assigned_scenarios || [];
      $("session-badge").textContent = `ID: ${state.participantId}`;
      $("btn-shared-exit").classList.remove("hidden");
      persistBrowserSession();
      updateReceiptDisplay();
      renderAssignedPreview();
      renderActiveScenarioCard();
      goToStep(2, true);
    });

    $("btn-view-info-only").addEventListener("click", () => goToStep(2, true));
    $("btn-goto-withdraw").addEventListener("click", () => switchView("withdraw"));
    $("btn-toggle-resume").addEventListener("click", () => $("resume-panel").classList.toggle("hidden"));
    $("btn-cancel-resume").addEventListener("click", () => $("resume-panel").classList.add("hidden"));

    $("btn-do-resume").addEventListener("click", async () => {
      const msg = $("resume-msg");
      msg.classList.add("hidden");
      const idVal = $("res-pid").value.trim();
      const tokVal = $("res-token").value.trim();
      const body = { resume_token: tokVal };
      if (idVal.toUpperCase().startsWith("SES-")) body.session_id = idVal;
      else body.participant_id = idVal;
      try {
        const res = await apiJson("/api/v7_7/session/resume", "POST", body);
        $("resume-panel").classList.add("hidden");
        await hydrateFromResume(res, tokVal);
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });

    // Screen 02 -> Screen 03 (start session automatically if user clicked Info directly)
    $("btn-s2-continue").addEventListener("click", async () => {
      if (!state.sessionId) {
        $("btn-start-new").click();
        return;
      }
      goToStep(3, true);
    });

    // Screen 03 Consent
    $("btn-consent-accept").addEventListener("click", async () => {
      const msgBox = $("consent-msg");
      try {
        const res = await apiJson("/api/v7_7/consent", "POST", {
          session_id: state.sessionId,
          resume_token: state.resumeToken,
          decision: "ACCEPT",
          is_adult_18_plus: $("chk-adult").checked,
          understands_research_purpose: $("chk-purpose").checked,
          understands_voluntary_withdrawal: $("chk-voluntary").checked,
          understands_prototype_limitations: $("chk-prototype").checked,
          consent_conversation_logging: $("chk-chatlog").checked,
          preferred_language: state.lang,
        });
        state.consented = Boolean(res.can_proceed);
        msgBox.className = "alert alert-ok";
        msgBox.textContent = state.lang === "km" ? res.message_km : res.message_en;
        updateReceiptDisplay();
        goToStep(4);
      } catch (err) {
        msgBox.className = "alert alert-danger";
        msgBox.textContent = err.message;
      }
    });

    $("btn-consent-decline").addEventListener("click", async () => {
      const msgBox = $("consent-msg");
      try {
        const res = await apiJson("/api/v7_7/consent", "POST", {
          session_id: state.sessionId,
          resume_token: state.resumeToken,
          decision: "DECLINE",
          is_adult_18_plus: false,
          understands_research_purpose: false,
          understands_voluntary_withdrawal: false,
          understands_prototype_limitations: false,
          consent_conversation_logging: false,
          preferred_language: state.lang,
        });
        state.consented = false;
        clearBrowserSession();
        msgBox.className = "alert alert-warn";
        msgBox.textContent = state.lang === "km" ? res.message_km : res.message_en;
      } catch (err) {
        msgBox.className = "alert alert-danger";
        msgBox.textContent = err.message;
      }
    });

    // Screen 04 Private Receipt actions
    $("btn-toggle-secrets").addEventListener("click", () => {
      state.secretsRevealed = !state.secretsRevealed;
      updateReceiptDisplay();
    });
    $("btn-copy-wcode").addEventListener("click", async () => {
      if (!state.withdrawalCode) return;
      try { await navigator.clipboard.writeText(state.withdrawalCode); } catch (_e) {}
      $("rcpt-feedback").textContent = "Withdrawal code copied.";
    });
    $("btn-copy-resume").addEventListener("click", async () => {
      if (!state.resumeToken) return;
      try { await navigator.clipboard.writeText(state.resumeToken); } catch (_e) {}
      $("rcpt-feedback").textContent = "Resume credential copied.";
    });
    $("btn-download-receipt").addEventListener("click", downloadReceiptFile);
    $("btn-final-download-receipt").addEventListener("click", downloadReceiptFile);
    $("btn-clear-receipt").addEventListener("click", () => {
      state.secretsRevealed = false;
      updateReceiptDisplay();
      $("rcpt-feedback").textContent = "Private codes masked on screen.";
    });
    $("btn-s4-withdraw").addEventListener("click", () => {
      $("wdr-pid").value = state.participantId || "";
      $("wdr-code").value = state.withdrawalCode || "";
      switchView("withdraw");
    });

    // Screen 05 Profile
    $("btn-save-profile").addEventListener("click", async () => {
      const res = await apiJson("/api/v7_7/profile", "POST", {
        session_id: state.sessionId,
        resume_token: state.resumeToken,
        participant_group: $("prof-group").value,
        age_group: $("prof-age").value,
        province_group: $("prof-province").value,
        education_level: $("prof-edu").value,
        business_experience: $("prof-exp").value,
        ai_familiarity: $("prof-ai").value,
        preferred_language: state.lang,
      });
      if (res.assigned_scenarios) {
        state.assignedScenarios = res.assigned_scenarios;
        renderAssignedPreview();
        renderActiveScenarioCard();
      }
      goToStep(6);
    });

    // Screen 07 AI Chat & Tasks
    $("sel-active-scenario").addEventListener("change", () => {
      renderActiveScenarioCard();
      $("task-saved-badge").textContent = "";
    });
    $("btn-fill-prompt").addEventListener("click", () => {
      const sc = getActiveScenario();
      if (!sc) return;
      $("eval-chat-input").value = state.lang === "km" ? sc.suggested_prompt_km : sc.suggested_prompt_en;
    });
    $("btn-send-eval-chat").addEventListener("click", async () => {
      const txt = $("eval-chat-input").value.trim();
      if (!txt || !state.consented) return;
      const sc = getActiveScenario();
      appendChatBubble("user", txt);
      $("eval-chat-input").value = "";
      $("btn-send-eval-chat").disabled = true;
      try {
        const res = await apiJson("/api/v7_7/chat", "POST", {
          session_id: state.sessionId,
          resume_token: state.resumeToken,
          scenario_code: sc ? sc.scenario_code : null,
          message: txt,
          language: state.lang,
          use_llm: false,
          top_n: 3,
        });
        const resp = res.response || {};
        if (Array.isArray(resp.recommendations) && resp.recommendations.length) {
          state.lastRecommendations = resp.recommendations;
        }
        const prof = (resp.memory_summary && resp.memory_summary.layer_2_confirmed_profile) || {};
        if (prof.investment_budget != null) {
          state.lastFinancialSummary = `Last tested budget: ${prof.investment_budget} ${prof.currency || "USD"} | Reserve: ${prof.emergency_reserve || 0} | Province: ${prof.province || "Unspecified"} (Simulated estimates only).`;
        }
        appendChatBubble("ai", resp.answer || JSON.stringify(resp));
      } catch (err) {
        appendChatBubble("ai", `Error: ${err.message}`);
      } finally {
        $("btn-send-eval-chat").disabled = false;
      }
    });
    $("btn-record-task").addEventListener("click", () => saveTaskAttemptWithOutcome(null, ""));
    $("btn-task-unable").addEventListener("click", () => saveTaskAttemptWithOutcome("not_completed", "Unable to complete"));
    $("btn-task-report-problem").addEventListener("click", () => saveTaskAttemptWithOutcome("completed_with_difficulty", "Problem reported"));

    // Ratings autosave hooks
    ["rec-rel", "rec-bud", "rec-real", "rec-exp", "rec-unrealistic", "rec-notes", "fin-res", "fin-cost", "fin-risk", "fin-sim-choice", "fin-notes", "conv-kh", "conv-clr", "conv-grm", "conv-voc", "conv-int", "conv-spd", "conv-notes"].forEach((id) => {
      const el = $(id);
      if (el) el.addEventListener("change", () => scheduleAutosave());
    });
    $("btn-save-progress-now").addEventListener("click", () => saveDraftNow(0));

    // Screen 12 -> Screen 13 Review
    $("btn-prepare-review").addEventListener("click", () => {
      const c = getLikertCounts();
      const tasksDone = Object.keys(state.completedScenarios).length;
      $("review-summary-box").textContent =
        `Participant ID: ${state.participantId} | Mode: ${state.study ? state.study.active_mode : "TEST"} | ` +
        `Recorded Tasks: ${tasksDone} | Answered (1–5): ${c.answeredNum} | Not Applicable (NA): ${c.naCount} | Unanswered: ${c.unansweredCount} (of ${c.total})`;
      if (c.unansweredCount > 0) {
        $("review-missing-box").textContent =
          `អ្នកនៅមានសំណួរចំនួន ${c.unansweredCount} ដែលមិនទាន់បានឆ្លើយ។ សំណួរទាំងនោះនឹងត្រូវកត់ត្រាជា UNANSWERED (មិនបម្លែងជា NA ឬ 0 ទេ)។ / ` +
          `${c.unansweredCount} questions are currently unanswered and will be recorded as UNANSWERED (never auto-converted to NA or 0).`;
        $("review-missing-box").classList.remove("hidden");
      } else {
        $("review-missing-box").classList.add("hidden");
      }
      goToStep(13);
    });

    async function executeFinalSubmission() {
      const errBox = $("submit-error-box");
      errBox.classList.add("hidden");
      const allItems = [];
      (state.questionnaire.sections || []).forEach((s) => s.questions.forEach((q) => allItems.push(q.item_code)));
      const answersPayload = {};
      // STRICT 5-STATE SEPARATION: Never convert unanswered to "NA"!
      allItems.forEach((ic) => {
        const v = state.likertAnswers[ic];
        if (v === "NA") {
          answersPayload[ic] = { response_value: null, response_status: "NOT_APPLICABLE" };
        } else if (typeof v === "number" && v >= 1 && v <= 5) {
          answersPayload[ic] = { response_value: v, response_status: "ANSWERED" };
        } else {
          answersPayload[ic] = { response_value: null, response_status: "UNANSWERED" };
        }
      });
      const sc = getActiveScenario();
      const scCode = sc ? sc.scenario_code : "SCENARIO_01";

      // Only include judgment rows when the participant actually provided input (zero fabricated 0 or 4 values!)
      const recJudgments = [];
      const recRel = parseOptionalInt($("rec-rel").value, 1, 5);
      const recBud = parseOptionalInt($("rec-bud").value, 1, 5);
      const recReal = parseOptionalInt($("rec-real").value, 1, 5);
      const recExp = parseOptionalInt($("rec-exp").value, 1, 5);
      const recFlag = $("rec-unrealistic").checked;
      const recNotes = $("rec-notes").value.trim();
      if (recRel !== null || recBud !== null || recReal !== null || recExp !== null || recFlag || recNotes) {
        recJudgments.push({
          scenario_code: scCode,
          business_id: "session_overall",
          business_name: "Overall Session Recommendations",
          relevance_rating: recRel,
          budget_fit_rating: recBud,
          cambodia_realism_rating: recReal,
          explanation_clarity_rating: recExp,
          unrealistic_flag: recFlag,
          notes: recNotes,
        });
      }

      const finJudgments = [];
      const finRes = parseOptionalInt($("fin-res").value, 1, 5);
      const finCost = parseOptionalInt($("fin-cost").value, 1, 5);
      const finRisk = parseOptionalInt($("fin-risk").value, 1, 5);
      const finChoice = parseOptionalChoice($("fin-sim-choice").value);
      const finNoticed = finChoice === "yes" ? true : (finChoice === "no" ? false : null);
      const finNotes = $("fin-notes").value.trim();
      if (finRes !== null || finCost !== null || finRisk !== null || finChoice !== null || finNotes) {
        finJudgments.push({
          scenario_code: scCode,
          budget_reserve_clarity: finRes,
          startup_cost_realism: finCost,
          risk_warning_clarity: finRisk,
          simulated_disclaimer_noticed: finNoticed,
          simulated_disclaimer_choice: finChoice,
          notes: finNotes,
        });
      }

      const convJudgments = [];
      const cKh = parseOptionalInt($("conv-kh").value, 1, 5);
      const cClr = parseOptionalInt($("conv-clr").value, 1, 5);
      const cGrm = parseOptionalInt($("conv-grm").value, 1, 5);
      const cVoc = parseOptionalInt($("conv-voc").value, 1, 5);
      const cInt = parseOptionalInt($("conv-int").value, 1, 5);
      const cSpd = parseOptionalInt($("conv-spd").value, 1, 5);
      const cNotes = $("conv-notes").value.trim();
      if (cKh !== null || cClr !== null || cGrm !== null || cVoc !== null || cInt !== null || cSpd !== null || cNotes) {
        convJudgments.push({
          scenario_code: scCode,
          khmer_naturalness: cKh,
          khmer_clarity: cClr,
          khmer_grammar: cGrm,
          khmer_vocabulary: cVoc,
          intent_understanding: cInt,
          response_speed_satisfaction: cSpd,
          notes: cNotes,
        });
      }

      $("btn-final-submit").disabled = true;
      try {
        const res = await apiJson("/api/v7_7/submit", "POST", {
          session_id: state.sessionId,
          resume_token: state.resumeToken,
          questionnaire_answers: answersPayload,
          recommendation_judgments: recJudgments,
          financial_judgments: finJudgments,
          conversation_judgments: convJudgments,
          open_feedback: state.openFeedback,
        });
        state.submitted = true;
        $("thank-you-box").textContent = state.lang === "km" ? res.message_km : res.message_en;
        $("final-pid").textContent = res.participant_id;
        $("final-wcode").textContent = state.withdrawalCode || "(Use your saved private receipt)";
        setSavePill("saved", "Submitted");
        goToStep(14, true);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
        $("btn-final-submit").disabled = false;
      }
    }

    // Final Submit with Unanswered-Questions Confirmation Modal
    $("btn-final-submit").addEventListener("click", () => {
      const c = getLikertCounts();
      if (c.unansweredCount > 0) {
        $("unans-modal-text").textContent =
          `អ្នកនៅមានសំណួរចំនួន ${c.unansweredCount} ដែលមិនទាន់បានឆ្លើយ។ តើអ្នកចង់ត្រឡប់ទៅបំពេញបន្ថែម ឬបញ្ជូនចម្លើយបច្ចុប្បន្ន?`;
        $("unans-modal-sub").textContent =
          `You have ${c.unansweredCount} unanswered question(s) (Answered: ${c.answeredNum}, NA: ${c.naCount}). Unanswered items will be recorded strictly as UNANSWERED, never as NA or 0.`;
        $("unanswered-confirm-modal").classList.remove("hidden");
        return;
      }
      executeFinalSubmission();
    });
    $("btn-unans-review").addEventListener("click", () => {
      $("unanswered-confirm-modal").classList.add("hidden");
      goToStep(11);
    });
    $("btn-unans-submit-anyway").addEventListener("click", () => {
      $("unanswered-confirm-modal").classList.add("hidden");
      executeFinalSubmission();
    });

    // Blinded Expert Review (ZERO preselected ratings; preserves explicit 0 vs null Unjudged!)
    $("btn-load-expert-pool").addEventListener("click", async () => {
      const scCode = $("exp-scenario").value;
      const pool = await apiJson(`/api/v7_7/expert/pool/${encodeURIComponent(scCode)}`);
      state.expertPool = pool;
      const box = $("expert-pool-container");
      box.innerHTML = "";
      const ctx = document.createElement("div");
      ctx.className = "scenario-box";
      ctx.textContent = `${pool.scenario_title_en} — ${pool.scenario_context_en} (Blinded Seed: ${pool.pool_seed}, Candidates: ${pool.candidate_count})`;
      box.appendChild(ctx);

      pool.candidates.forEach((cand) => {
        const row = document.createElement("div");
        row.className = "likert-item";
        const h = document.createElement("div");
        h.className = "likert-q";
        h.textContent = `#${cand.display_order}: ${cand.name_en} / ${cand.name_km} (${cand.category}, est. $${cand.startup_cost_min_usd || "?"}–$${cand.startup_cost_max_usd || "?"})`;
        row.appendChild(h);
        const sel = document.createElement("select");
        sel.dataset.bid = cand.business_id;
        sel.className = "exp-rel-sel";
        [
          ["", "សូមជ្រើសរើស / Please select (Unjudged)"],
          ["0", "0 - Irrelevant / មិនពាក់ព័ន្ធ"],
          ["1", "1 - Slightly Relevant / ពាក់ព័ន្ធតិចតួច"],
          ["2", "2 - Relevant / ពាក់ព័ន្ធ"],
          ["3", "3 - Highly Relevant / ពាក់ព័ន្ធខ្លាំង"],
        ].forEach(([v, tx]) => {
          const o = document.createElement("option");
          o.value = v; o.textContent = tx; if (v === "") o.selected = true;
          sel.appendChild(o);
        });
        row.appendChild(sel);
        box.appendChild(row);
      });

      const submitBtn = document.createElement("button");
      submitBtn.type = "button";
      submitBtn.className = "btn btn-primary";
      submitBtn.textContent = "Submit Blinded Expert Ratings";
      submitBtn.addEventListener("click", async () => {
        const msg = $("expert-status-msg");
        if (!state.sessionId || !state.consented) {
          msg.className = "alert alert-danger";
          msg.textContent = "Please complete Informed Consent in Tab 1 first.";
          return;
        }
        const ratings = [];
        box.querySelectorAll(".exp-rel-sel").forEach((sel) => {
          // Explicit "0" -> 0 (Irrelevant); "" -> null (UNANSWERED / Unjudged)!
          const score = parseOptionalInt(sel.value, 0, 3);
          ratings.push({ business_id: sel.dataset.bid, relevance_score: score, comment: "" });
        });
        try {
          const r = await apiJson("/api/v7_7/expert/submit", "POST", {
            session_id: state.sessionId,
            resume_token: state.resumeToken,
            scenario_code: pool.scenario_code,
            pool_seed: pool.pool_seed,
            ratings,
            overall_comment: "",
          });
          msg.className = "alert alert-ok";
          msg.textContent = `Blinded ratings saved (${r.judged_candidates} judged, ${r.unjudged_candidates} unjudged; linked server-side).`;
        } catch (err) {
          msg.className = "alert alert-danger";
          msg.textContent = err.message;
        }
      });
      box.appendChild(submitBtn);
    });

    // Khmer Language Review (ZERO preselected ratings; "" -> null UNANSWERED, "NA" -> "NA")
    $("btn-submit-khmer-review").addEventListener("click", async () => {
      const msg = $("khmer-status-msg");
      if (!state.sessionId || !state.consented) {
        msg.className = "alert alert-danger";
        msg.textContent = "Please complete Informed Consent in Tab 1 first.";
        return;
      }
      const scores = {};
      (state.questionnaire.khmer_review_criteria || []).forEach((c) => {
        const v = $(`kh_crit_${c.code}`).value;
        if (v === "NA") scores[c.code] = "NA";
        else scores[c.code] = parseOptionalInt(v, 1, 5);
      });
      const flags = [];
      document.querySelectorAll(".kh-flag-chk:checked").forEach((el) => flags.push(el.value));
      try {
        const res = await apiJson("/api/v7_7/khmer-review/submit", "POST", {
          session_id: state.sessionId,
          resume_token: state.resumeToken,
          scenario_code: $("kh-scenario").value,
          sample_reference: $("kh-sample-ref").value || "session_chat",
          criteria_scores: scores,
          issue_flags: flags,
          notes: $("kh-notes").value,
        });
        msg.className = "alert alert-ok";
        msg.textContent = `Khmer language review saved (${res.criteria_count} criteria, ${res.issue_flags.length} issue flags).`;
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });

    // Withdrawal with explicit confirmation dialog
    $("btn-open-withdraw-confirm").addEventListener("click", () => {
      const pid = $("wdr-pid").value.trim();
      const code = $("wdr-code").value.trim();
      const msg = $("withdraw-status-msg");
      if (!pid || !code) {
        msg.className = "alert alert-danger";
        msg.textContent = "Please enter both your Participant ID and private Withdrawal Code.";
        return;
      }
      $("modal-wdr-pid").textContent = pid;
      $("withdraw-modal").classList.remove("hidden");
    });
    $("btn-cancel-withdraw-modal").addEventListener("click", () => $("withdraw-modal").classList.add("hidden"));
    $("btn-confirm-withdraw-final").addEventListener("click", async () => {
      $("withdraw-modal").classList.add("hidden");
      const msg = $("withdraw-status-msg");
      try {
        const res = await apiJson("/api/v7_7/withdraw", "POST", {
          participant_id: $("wdr-pid").value.trim(),
          withdrawal_code: $("wdr-code").value.trim(),
          reason: $("wdr-reason").value.trim(),
        });
        msg.className = "alert alert-ok";
        msg.textContent = state.lang === "km" ? `${res.message_km} ${res.limitation_note_km || ""}` : `${res.message_en} ${res.limitation_note_en || ""}`;
        if (state.participantId && state.participantId.toUpperCase() === $("wdr-pid").value.trim().toUpperCase()) {
          clearBrowserSession();
        }
      } catch (err) {
        msg.className = "alert alert-danger";
        msg.textContent = err.message;
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
