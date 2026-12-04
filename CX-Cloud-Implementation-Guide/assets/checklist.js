(function () {
  const STORAGE_KEY = "cx-cloud-implementation-checklist-v1";

  function loadState() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch {
      return {};
    }
  }

  function saveState(state) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }

  function formatDuration(totalMinutes) {
    if (!totalMinutes) return "0 min";
    const hours = Math.floor(totalMinutes / 60);
    const mins = totalMinutes % 60;
    if (hours && mins) return hours + " hr " + mins + " min";
    if (hours) return hours + (hours === 1 ? " hr" : " hr");
    return mins + " min";
  }

  function estimateMinutes(box) {
    return parseInt(box.getAttribute("data-estimate-min") || "0", 10) || 0;
  }

  function updateSectionEstimates() {
    document.querySelectorAll(".checklist section").forEach((section) => {
      const boxes = section.querySelectorAll('input[type="checkbox"][data-estimate-min]');
      let total = 0;
      boxes.forEach((box) => {
        total += estimateMinutes(box);
      });
      const badge = section.querySelector(".section-estimate");
      if (badge && total) {
        badge.textContent = "(" + formatDuration(total) + " est.)";
      }
    });
  }

  function updateProgress() {
    const boxes = document.querySelectorAll('.checklist input[type="checkbox"][data-id]');
    const total = boxes.length;
    let done = 0;
    let totalMin = 0;
    let remainingMin = 0;
    boxes.forEach((box) => {
      const mins = estimateMinutes(box);
      totalMin += mins;
      if (box.checked) done += 1;
      else remainingMin += mins;
    });
    const pct = total ? Math.round((done / total) * 100) : 0;
    const fill = document.getElementById("progress-fill");
    const label = document.getElementById("progress-label");
    const timeLabel = document.getElementById("time-label");
    if (fill) fill.style.width = pct + "%";
    if (label) label.textContent = done + " of " + total + " complete (" + pct + "%)";
    if (timeLabel) {
      timeLabel.textContent =
        "Total estimate: " +
        formatDuration(totalMin) +
        " · Remaining: " +
        formatDuration(remainingMin);
    }
  }

  function bind() {
    const state = loadState();
    document.querySelectorAll('.checklist input[type="checkbox"][data-id]').forEach((box) => {
      const id = box.getAttribute("data-id");
      if (id && state[id]) box.checked = true;
      box.addEventListener("change", () => {
        const next = loadState();
        if (box.checked) next[id] = true;
        else delete next[id];
        saveState(next);
        updateProgress();
        box.closest("label")?.classList.toggle("done", box.checked);
      });
      box.closest("label")?.classList.toggle("done", box.checked);
    });
    updateSectionEstimates();
    updateProgress();

    const resetBtn = document.getElementById("reset-checklist");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        if (!confirm("Clear all checklist progress on this browser?")) return;
        localStorage.removeItem(STORAGE_KEY);
        document.querySelectorAll('.checklist input[type="checkbox"][data-id]').forEach((box) => {
          box.checked = false;
          box.closest("label")?.classList.remove("done");
        });
        updateProgress();
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bind);
  } else {
    bind();
  }
})();