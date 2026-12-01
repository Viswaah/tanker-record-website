const dateInput = document.getElementById("date");
const dayInput = document.getElementById("day");

function updateDay() {
  if (!dateInput.value) { dayInput.value = ""; return; }
  const parts = dateInput.value.split("-").map(Number);
  const localDate = new Date(parts[0], parts[1] - 1, parts[2]);
  dayInput.value = localDate.toLocaleDateString("en-IN", { weekday: "long" });
}
dateInput.addEventListener("change", updateDay);

function updateDifference(prefix) {
  const invoice = document.getElementById(prefix + "_invoice").value;
  const load = document.getElementById(prefix + "_load").value;
  const output = document.getElementById(prefix + "_difference");
  if (invoice !== "" && load !== "" && Number.isFinite(Number(invoice)) && Number.isFinite(Number(load))) {
    output.value = (Number(load) - Number(invoice)).toString();
  } else {
    output.value = "";
  }
}
["ms", "hsd"].forEach(prefix => {
  document.getElementById(prefix + "_invoice").addEventListener("input", () => updateDifference(prefix));
  document.getElementById(prefix + "_load").addEventListener("input", () => updateDifference(prefix));
});

document.getElementById("logo").addEventListener("change", function () {
  document.getElementById("fileName").textContent = this.files.length ? this.files[0].name : "PNG or JPG/JPEG · Maximum 5 MB";
});

document.getElementById("recordForm").addEventListener("reset", () => {
  setTimeout(() => {
    updateDay();
    updateDifference("ms");
    updateDifference("hsd");
    document.getElementById("fileName").textContent = "PNG or JPG/JPEG · Maximum 5 MB";
  }, 0);
});
