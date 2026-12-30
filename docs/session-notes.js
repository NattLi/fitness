(() => {
  "use strict";

  const form = document.getElementById("notes-form");
  if (!form) return;
  const fields = Array.from(form.querySelectorAll("textarea[data-name]"));
  const status = document.getElementById("notes-status");
  const now = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  const date = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const planType = form.dataset.planType;
  const profile = form.dataset.profile || "Natt";
  const key = profile === "Natt" ? `natt-fitness-notes-${date}-${planType}` : `natt-fitness-notes-${profile}-${date}-${planType}`;

  try {
    const saved = JSON.parse(localStorage.getItem(key) || "{}");
    fields.forEach((field) => { field.value = saved[field.dataset.name] || ""; });
  } catch (_) {
    status.textContent = "浏览器无法读取本机草稿，请在离开前保存 JSON。";
  }
  form.hidden = false;

  form.addEventListener("input", () => {
    try {
      const notes = Object.fromEntries(fields.map((field) => [field.dataset.name, field.value]));
      localStorage.setItem(key, JSON.stringify(notes));
    } catch (_) {
      status.textContent = "浏览器无法保存本机草稿，请在离开前保存 JSON。";
    }
  });

  document.getElementById("notes-reset").addEventListener("click", () => {
    if (fields.some((field) => field.value.trim()) && !window.confirm("清空今天的训练备注？")) return;
    fields.forEach((field) => { field.value = ""; });
    try { localStorage.removeItem(key); } catch (_) {}
    status.textContent = "备注已清空。";
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const exercises = fields
      .filter((field) => field.value.trim())
      .map((field) => ({name: field.dataset.name, note: field.value.trim()}));
    if (!exercises.length) {
      status.textContent = "请先填写至少一个动作的备注。";
      fields[0]?.focus();
      return;
    }
    const data = {
      schema_version: 2, source: "web_session_notes", profile, date,
      plan_type: planType, plan_title: form.dataset.planTitle, exercises
    };
    const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], {type: "application/json;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${date}-${profile.toLowerCase()}-day-${planType.toLowerCase()}-notes.json`;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1500);
    status.textContent = "JSON 已下载。";
  });
})();

