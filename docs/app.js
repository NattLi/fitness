document.querySelectorAll(".filter").forEach((button) => {
  button.addEventListener("click", () => {
    const selected = button.dataset.filter;
    document.querySelectorAll(".filter").forEach((item) => {
      const active = item === button;
      item.classList.toggle("active", active);
      item.setAttribute("aria-pressed", String(active));
    });
    document.querySelectorAll(".workout-card").forEach((card) => {
      card.hidden = selected !== "ALL" && card.dataset.type !== selected;
    });
  });
});

function revealLinkedWorkout() {
  const id = window.location.hash.slice(1);
  const workout = document.getElementById(id);
  if (!workout || !workout.classList.contains("workout-card")) return;
  if (workout.hidden) document.querySelector('.filter[data-filter="ALL"]').click();
  workout.open = true;
  workout.scrollIntoView({ block: "start" });
}

window.addEventListener("hashchange", revealLinkedWorkout);
revealLinkedWorkout();
