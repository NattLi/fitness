(() => {
  "use strict";

  const form = document.getElementById("notes-form");
  if (!form) return;
  const config = JSON.parse(document.getElementById("notes-config").textContent);
  const list = document.getElementById("notes-exercises");
  const statusLine = document.getElementById("notes-status");
  const progress = document.getElementById("notes-progress");
  const storageKey = "natt-fitness-session-draft-v1";
  let plan = config;

  const localDate = () => {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  };
  const field = (card, name) => card.querySelector(`[data-field="${name}"]`);
  const value = (card, name) => field(card, name).value.trim();
  const number = (raw) => raw === "" || raw == null ? null : Number(raw);
  const say = (message) => { statusLine.textContent = message; };
  const newExercise = (exercise = {}) => ({
    name: exercise.name || "",
    kind: exercise.kind || "strength",
    target: exercise.target || "",
    cue: exercise.cue || "",
    custom: Boolean(exercise.custom),
    status: "pending",
    rows: []
  });

  function makeRow(index, saved = {}) {
    const row = document.createElement("div");
    row.className = "set-row";
    row.innerHTML = `<span class="set-index"></span>
      <label>重量 kg<input data-row-field="load_kg" type="number" min="0" step="any" inputmode="decimal" placeholder="统一值"></label>
      <label>次数<input data-row-field="reps" type="number" min="1" step="1" inputmode="numeric" placeholder="统一值"></label>`;
    row.querySelector(".set-index").textContent = `第 ${index + 1} 组`;
    row.querySelector('[data-row-field="load_kg"]').value = saved.load_kg ?? "";
    row.querySelector('[data-row-field="reps"]').value = saved.reps ?? "";
    return row;
  }

  function syncRows(card, savedRows) {
    const rows = card.querySelector(".set-rows");
    const raw = Number(value(card, "set_count"));
    const count = Number.isInteger(raw) && raw >= 1 && raw <= 50 ? raw : 0;
    if (savedRows) {
      rows.replaceChildren(...savedRows.slice(0, count).map((row, i) => makeRow(i, row)));
    }
    while (rows.children.length > count) rows.lastElementChild.remove();
    while (rows.children.length < count) rows.append(makeRow(rows.children.length));
    card.querySelector(".set-help").hidden = count > 0;
  }

  function showKind(card) {
    const kind = value(card, "kind");
    card.querySelectorAll("fieldset[data-kind]").forEach((group) => {
      const active = group.dataset.kind === kind;
      group.hidden = !active;
      group.disabled = !active;
    });
  }

  function readCard(card) {
    const rows = Array.from(card.querySelectorAll(".set-row"), (row) => ({
      load_kg: row.querySelector('[data-row-field="load_kg"]').value,
      reps: row.querySelector('[data-row-field="reps"]').value
    }));
    return {
      name: value(card, "name"), kind: value(card, "kind"),
      target: card.dataset.target, cue: card.dataset.cue,
      custom: card.dataset.custom === "true", status: card.dataset.status,
      load_kind: value(card, "load_kind"), load_kg: value(card, "load_kg"),
      set_count: value(card, "set_count"), reps_per_set: value(card, "reps_per_set"),
      duration_min: value(card, "duration_min"), distance_km: value(card, "distance_km"),
      heart_rate_avg: value(card, "heart_rate_avg"), feeling: value(card, "feeling"), rows
    };
  }

  function hasData(exercise) {
    if (exercise.feeling || (exercise.custom && exercise.name)) return true;
    if (exercise.kind === "strength") {
      return Boolean(exercise.load_kind !== "unspecified" || exercise.load_kg !== "" ||
        exercise.set_count !== "" || exercise.reps_per_set !== "" ||
        exercise.rows.some((row) => row.load_kg !== "" || row.reps !== ""));
    }
    if (exercise.kind === "cardio") {
      return exercise.duration_min !== "" || exercise.distance_km !== "" || exercise.heart_rate_avg !== "";
    }
    return false;
  }

  function updateCard(card) {
    const data = readCard(card);
    const label = data.status === "completed" ? "已完成" : data.status === "skipped" ? "已跳过" :
      hasData(data) ? "已填写" : "未填写";
    card.querySelector(".note-name").textContent = data.name || "临时动作";
    card.querySelector(".note-state").textContent = label;
    card.querySelector(".note-complete").textContent = data.status === "completed" ? "取消完成" : "标记完成";
    card.querySelector(".note-skip").textContent = data.status === "skipped" ? "撤销跳过" : "跳过";
    card.classList.toggle("is-complete", data.status === "completed");
    card.classList.toggle("is-skipped", data.status === "skipped");
  }

  function updateProgress() {
    const cards = Array.from(list.children);
    const completed = cards.filter((card) => card.dataset.status === "completed").length;
    const skipped = cards.filter((card) => card.dataset.status === "skipped").length;
    progress.textContent = `${completed} / ${cards.length} 项完成${skipped ? ` · ${skipped} 项跳过` : ""}`;
  }

  function addCard(exercise, open = false) {
    const card = document.createElement("details");
    card.className = "note-exercise";
    card.dataset.status = exercise.status || "pending";
    card.dataset.custom = String(Boolean(exercise.custom));
    card.dataset.target = exercise.target || "";
    card.dataset.cue = exercise.cue || "";
    card.open = open;
    card.innerHTML = `<summary><span class="note-index"></span><span class="note-name"></span><span class="note-state"></span></summary>
      <div class="note-body">
        <p class="note-target"></p>
        <div class="note-fields">
          <label>动作名称<input data-field="name" type="text" maxlength="100" placeholder="输入动作名称"></label>
          <label>类型<select data-field="kind"><option value="strength">力量</option><option value="cardio">有氧</option><option value="other">其他</option></select></label>
        </div>
        <fieldset data-kind="strength" class="note-kind">
          <legend>力量记录</legend>
          <label>重量类型<select data-field="load_kind"><option value="unspecified">未注明</option><option value="external">负重</option><option value="per_side">每侧负重</option><option value="assistance">辅助重量</option><option value="bodyweight">自重</option></select></label>
          <div class="note-fields three-fields">
            <label>重量 kg<input data-field="load_kg" type="number" min="0" step="any" inputmode="decimal" placeholder="例如 20"></label>
            <label>组数<input data-field="set_count" type="number" min="1" max="50" step="1" inputmode="numeric" placeholder="例如 4"></label>
            <label>每组次数<input data-field="reps_per_set" type="number" min="1" step="1" inputmode="numeric" placeholder="例如 12"></label>
          </div>
          <details class="set-details"><summary>逐组调整重量和次数</summary>
            <p class="set-help">先填写组数，再逐组填写。留空的项使用上面的统一值。</p>
            <div class="set-rows"></div><p class="set-caption">逐组留空时使用上面的统一值。</p>
          </details>
        </fieldset>
        <fieldset data-kind="cardio" class="note-kind">
          <legend>有氧记录</legend>
          <div class="note-fields three-fields">
            <label>时长（分钟）<input data-field="duration_min" type="number" min="0" step="any" inputmode="decimal" placeholder="例如 25"></label>
            <label>距离 km<input data-field="distance_km" type="number" min="0" step="any" inputmode="decimal" placeholder="例如 2.5"></label>
            <label>平均心率<input data-field="heart_rate_avg" type="number" min="1" step="1" inputmode="numeric" placeholder="bpm"></label>
          </div>
        </fieldset>
        <label>这个动作的主观感受<textarea data-field="feeling" rows="2" placeholder="例如最后一组吃力、哪里发力明显"></textarea></label>
        <div class="note-card-actions"><button type="button" class="note-complete">标记完成</button>
          <button type="button" class="note-skip">跳过</button><button type="button" class="note-remove">移除</button></div>
      </div>`;
    card.querySelector(".note-target").textContent = [exercise.target, exercise.cue].filter(Boolean).join(" · ");
    card.querySelector(".note-target").hidden = !exercise.target && !exercise.cue;
    card.querySelector(".note-remove").hidden = !exercise.custom;
    const defaults = {name: "", kind: "strength", load_kind: "unspecified"};
    card.querySelectorAll("[data-field]").forEach((input) => {
      const key = input.dataset.field;
      input.value = exercise[key] ?? defaults[key] ?? "";
    });
    list.append(card);
    syncRows(card, exercise.rows || []);
    showKind(card);
    renumber();
    updateCard(card);
    return card;
  }

  function renumber() {
    Array.from(list.children).forEach((card, i) => {
      card.querySelector(".note-index").textContent = String(i + 1).padStart(2, "0");
    });
    updateProgress();
  }

  function draft() {
    return {
      version: 1, plan_type: plan.plan_type, plan_title: plan.plan_title,
      date: form.elements.date.value,
      session_feeling: form.elements.session_feeling.value,
      context: form.elements.context.value,
      exercises: Array.from(list.children, readCard)
    };
  }

  function persist() {
    try {
      localStorage.setItem(storageKey, JSON.stringify(draft()));
    } catch (_) {
      say("浏览器无法保存本机草稿，请在离开前下载 JSON。");
    }
  }

  function loadDraft() {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      return saved && saved.version === 1 && Array.isArray(saved.exercises) &&
        typeof saved.plan_type === "string" && typeof saved.plan_title === "string" ? saved : null;
    } catch (_) { return null; }
  }

  function populate(saved) {
    plan = saved ? {plan_type: saved.plan_type, plan_title: saved.plan_title} : config;
    form.elements.date.value = saved?.date || localDate();
    form.elements.session_feeling.value = saved?.session_feeling || "";
    form.elements.context.value = saved?.context || "";
    document.getElementById("notes-plan").textContent = `Day ${plan.plan_type} · ${plan.plan_title}`;
    list.replaceChildren();
    const exercises = saved ? saved.exercises : config.exercises.map(newExercise);
    exercises.forEach((exercise, i) => addCard(exercise, i === 0));
    renumber();
  }

  const saved = loadDraft();
  populate(saved);
  form.hidden = false;
  if (saved) say("已恢复当前浏览器的草稿。开始新训练时可清空本机草稿。");

  form.addEventListener("input", (event) => {
    const card = event.target.closest(".note-exercise");
    if (card) {
      if (card.dataset.status !== "pending") card.dataset.status = "pending";
      if (event.target.dataset.field === "kind") showKind(card);
      updateCard(card);
      updateProgress();
    }
    persist();
  });
  form.addEventListener("change", (event) => {
    const card = event.target.closest(".note-exercise");
    if (card && event.target.dataset.field === "set_count") syncRows(card);
    if (card && event.target.dataset.field === "kind") showKind(card);
    persist();
  });

  list.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    const card = button?.closest(".note-exercise");
    if (!card) return;
    if (button.classList.contains("note-remove")) {
      if (hasData(readCard(card)) && !window.confirm("移除这个临时动作及其备注？")) return;
      card.remove();
      renumber();
    } else if (button.classList.contains("note-complete") || button.classList.contains("note-skip")) {
      const chosen = button.classList.contains("note-complete") ? "completed" : "skipped";
      if (!value(card, "name")) {
        say("请先填写动作名称。");
        field(card, "name").focus();
        return;
      }
      syncRows(card);
      card.dataset.status = card.dataset.status === chosen ? "pending" : chosen;
      updateCard(card);
      updateProgress();
      if (card.dataset.status !== "pending") {
        card.open = false;
        const next = Array.from(list.children).find((item) => item.dataset.status === "pending" && !item.open);
        if (next) next.open = true;
      }
    } else return;
    persist();
  });

  document.getElementById("notes-add").addEventListener("click", () => {
    const card = addCard(newExercise({custom: true}), true);
    field(card, "name").focus();
    persist();
  });

  document.getElementById("notes-reset").addEventListener("click", () => {
    if (!window.confirm("清空当前浏览器中的这份训练草稿并开始新记录？已下载的 JSON 不受影响。")) return;
    try { localStorage.removeItem(storageKey); } catch (_) {}
    populate(null);
    say("已清空草稿，已载入当前训练计划。");
  });

  function exportExercise(raw) {
    const status = raw.status === "pending" ? (hasData(raw) ? "partial" : "unrecorded") : raw.status;
    const result = {name: raw.name, kind: raw.kind, status, feeling: raw.feeling || null};
    if (raw.kind === "strength") {
      const count = number(raw.set_count);
      const load = number(raw.load_kg);
      const reps = number(raw.reps_per_set);
      Object.assign(result, {
        load_kind: raw.load_kind, load_kg: load, set_count: count, reps_per_set: reps,
        sets: Array.from({length: count || 0}, (_, i) => ({
          set_number: i + 1,
          load_kg: number(raw.rows[i]?.load_kg) ?? load,
          reps: number(raw.rows[i]?.reps) ?? reps
        }))
      });
    } else if (raw.kind === "cardio") {
      Object.assign(result, {
        duration_min: number(raw.duration_min), distance_km: number(raw.distance_km),
        heart_rate_avg: number(raw.heart_rate_avg)
      });
    }
    return result;
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    Array.from(list.children).forEach((card) => syncRows(card));
    const invalid = Array.from(form.elements).find((input) => input.willValidate && !input.validity.valid);
    if (invalid) {
      const card = invalid.closest(".note-exercise");
      if (card) card.open = true;
      const details = invalid.closest(".set-details");
      if (details) details.open = true;
      invalid.reportValidity();
      return;
    }
    const unnamed = Array.from(list.children).find((card) => !value(card, "name"));
    if (unnamed) {
      unnamed.open = true;
      field(unnamed, "name").focus();
      say("请填写临时动作名称，或移除该动作。");
      return;
    }
    const current = draft();
    if (!current.session_feeling.trim() && !current.context.trim() &&
      !current.exercises.some((item) => item.status !== "pending" || hasData(item))) {
      say("请先填写至少一项训练数据或体感，再保存 JSON。");
      return;
    }
    const payload = {
      schema_version: 1, source: "web_session_notes", date: current.date,
      plan_type: plan.plan_type, plan_title: plan.plan_title,
      session_feeling: current.session_feeling.trim() || null,
      context: current.context.trim() || null,
      exercises: current.exercises.map(exportExercise)
    };
    const blob = new Blob([JSON.stringify(payload, null, 2) + "\n"], {type: "application/json;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${current.date}-day-${plan.plan_type.toLowerCase()}-notes.json`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1500);
    persist();
    say("JSON 已下载。未标记完成的项目会保留为已填写或未填写，草稿仍保存在本机。");
  });
})();

