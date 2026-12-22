// Local illustration of the two demo graders. Recorded results come from Python.
const answer = document.querySelector("#answer");
function score() {
  const loose = answer.value.includes("42");
  const fixed = answer.value.trim() === "42";
  document.querySelector("#loose").value = loose ? "1.00" : "0.00";
  document.querySelector("#fixed").value = fixed ? "1.00" : "0.00";
  document.querySelector("#explain").textContent = fixed
    ? "Both graders accept the single correct answer."
    : loose ? "The reply contains 42. Only the loose grader gives it full credit."
            : "Neither grader found the answer 42. Both give zero credit.";
}
document.querySelector("#try").addEventListener("submit", event => {
  event.preventDefault();
  score();
});
answer.addEventListener("input", score);
for (const button of document.querySelectorAll("[data-answer]")) {
  button.addEventListener("click", () => {
    answer.value = button.dataset.answer === "list"
      ? Array.from({ length: 1000 }, (_, i) => i).join(" ") : button.dataset.answer;
    score();
  });
}
const copy = document.querySelector("#copy");
copy.addEventListener("click", async () => {
  const code = document.querySelector(".command code");
  try {
    await navigator.clipboard.writeText(code.textContent);
    copy.textContent = "Copied";
  } catch {
    window.getSelection().selectAllChildren(code);
    copy.textContent = "Selected";
  }
  setTimeout(() => {copy.textContent = "Copy";}, 2000);
});
