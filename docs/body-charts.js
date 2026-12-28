document.querySelectorAll(".chart-interactive").forEach((chart) => {
  const controls = chart.querySelector(".chart-ranges");
  const readout = chart.querySelector(".chart-readout");
  let activePoint = null;

  function currentView() {
    return chart.querySelector(".chart-view:not([hidden])");
  }

  function selectPoint(point) {
    if (!point) return;
    if (activePoint) {
      activePoint.classList.remove("is-active");
      activePoint.setAttribute("aria-pressed", "false");
    }
    activePoint = point;
    point.classList.add("is-active");
    point.setAttribute("aria-pressed", "true");
    const view = point.closest(".chart-view");
    const guide = view.querySelector(".chart-guide");
    guide.setAttribute("x1", point.dataset.x);
    guide.setAttribute("x2", point.dataset.x);
    view.classList.add("has-selection");
    readout.textContent = point.dataset.label;
    readout.hidden = false;
  }

  function selectNearest(event, svg) {
    const transform = svg.getScreenCTM();
    if (!transform) return;
    const position = new DOMPoint(event.clientX, event.clientY).matrixTransform(transform.inverse());
    const points = [...svg.querySelectorAll(".chart-point")];
    const nearest = points.reduce((best, point) => {
      const distance = (p) => Math.abs(Number(p.dataset.x) - position.x)
        + Math.abs(Number(p.dataset.y) - position.y) * 0.15;
      return !best || distance(point) < distance(best) ? point : best;
    }, null);
    selectPoint(nearest);
  }

  chart.querySelectorAll(".chart-view svg").forEach((svg) => {
    svg.addEventListener("pointermove", (event) => {
      if (event.pointerType === "mouse" || event.buttons) selectNearest(event, svg);
    });
    svg.addEventListener("pointerdown", (event) => selectNearest(event, svg));
    svg.querySelectorAll(".chart-point").forEach((point, index, points) => {
      point.addEventListener("focus", () => selectPoint(point));
      point.addEventListener("click", () => selectPoint(point));
      point.addEventListener("keydown", (event) => {
        let next;
        if (event.key === "ArrowRight") next = points[Math.min(index + 1, points.length - 1)];
        else if (event.key === "ArrowLeft") next = points[Math.max(index - 1, 0)];
        else if (event.key === "Home") next = points[0];
        else if (event.key === "End") next = points[points.length - 1];
        else if (event.key === "Enter" || event.key === " ") next = point;
        else return;
        event.preventDefault();
        next.focus({ preventScroll: true });
        selectPoint(next);
      });
    });
  });

  controls.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      if (button.getAttribute("aria-pressed") === "true") return;
      controls.querySelectorAll("button").forEach((item) => {
        item.setAttribute("aria-pressed", String(item === button));
      });
      chart.querySelectorAll(".chart-view").forEach((view) => {
        view.hidden = view.dataset.view !== button.dataset.range;
        view.classList.remove("has-selection");
      });
      if (activePoint) {
        activePoint.classList.remove("is-active");
        activePoint.setAttribute("aria-pressed", "false");
      }
      activePoint = null;
      const points = currentView().querySelectorAll(".chart-point");
      if (points.length) selectPoint(points[points.length - 1]);
      else readout.hidden = true;
    });
  });

  controls.hidden = false;
  const points = currentView().querySelectorAll(".chart-point");
  if (points.length) selectPoint(points[points.length - 1]);
});
