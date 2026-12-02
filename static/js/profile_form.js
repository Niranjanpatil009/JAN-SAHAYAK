/* Progressive enhancement for the profile wizard: show/hide conditional questions, live age, district suggestions.
   The server re-checks everything, so the form still works (with an extra round-trip) if this script fails to load. */
document.addEventListener("DOMContentLoaded", function () {
  var form = document.getElementById("profile-form");
  if (!form || !window.JSRules) return;
  var wraps = Array.prototype.slice.call(form.querySelectorAll("[data-show-if]"));

  function values() {                                   // only enabled (i.e. visible) controls count, like the server
    var v = {};
    Array.prototype.forEach.call(form.elements, function (el) {
      if (!el.name || el.disabled || ((el.type === "checkbox" || el.type === "radio") && !el.checked)) return;
      v[el.name] = el.value;
    });
    return v;
  }
  function update() {                                   // parents come before children in the DOM, so one pass is enough
    wraps.forEach(function (w) {
      var show = JSRules.evaluate(JSON.parse(w.dataset.showIf), values());
      w.classList.toggle("d-none", !show);
      w.querySelectorAll("input,select,textarea").forEach(function (el) { el.disabled = !show; });
    });
    var state = form.elements.state, district = form.elements.district;
    if (state && district) { if (state.value === "Maharashtra") district.setAttribute("list", "mh-districts"); else district.removeAttribute("list"); }
  }
  function showAge() {
    var dob = form.elements.date_of_birth, out = document.getElementById("age-out");
    if (!dob || !out) return;
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dob.value);
    if (!m) { out.textContent = ""; return; }
    var t = new Date(), age = t.getFullYear() - +m[1] - ((t.getMonth() + 1 < +m[2] || (t.getMonth() + 1 === +m[2] && t.getDate() < +m[3])) ? 1 : 0);
    out.innerHTML = age >= 0 && age <= 120 ? out.dataset.label + ": <b>" + age + "</b> " + out.dataset.years : "";
  }
  function onChange(e) {
    if (e.target.name === "occupation" && e.target.value === "student" && form.elements.currently_studying && !form.elements.currently_studying.value) form.elements.currently_studying.value = "yes";
    if (e.target.name === "state" && form.elements.district) form.elements.district.value = "";
    update(); showAge();
  }
  form.addEventListener("input", onChange); form.addEventListener("change", onChange);
  update();
});
