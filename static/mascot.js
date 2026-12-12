const mascot = document.querySelector("#mascot");
function hop() {
  mascot.classList.remove("play");
  void mascot.offsetWidth;
  mascot.classList.add("play");
}
mascot.addEventListener("click", hop);
document.addEventListener("journey-planned", hop);
