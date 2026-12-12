document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      const message = form.dataset.confirm || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  document.querySelectorAll(".quiz-option").forEach((option) => {
    const input = option.querySelector('input[type="radio"]');
    if (!input) return;
    input.addEventListener("change", () => {
      document.querySelectorAll(`.quiz-option[data-question="${option.dataset.question}"]`).forEach((item) => {
        item.classList.remove("selected");
      });
      option.classList.add("selected");
    });
  });
});
