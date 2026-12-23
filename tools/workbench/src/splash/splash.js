/* The splash page's one function, called by the shell (src/main.rs, `show`) with JSON-encoded arguments. Text only: no HTML is built. */
"use strict";
(function () {
  const started = Date.now();
  const $ = (id) => document.getElementById(id);
  const timer = setInterval(() => {
    if (document.body.dataset.state === "starting") $("elapsed").textContent = " · " + Math.round((Date.now() - started) / 1000) + " s";
  }, 500);
  window.FreyjaSplash = Object.freeze({
    show(state, text, lines) {
      document.body.dataset.state = state;
      $("state").textContent = state === "error" ? "The app's server did not start" : "Starting the app's server";
      $("msg").textContent = text || "";
      $("out").textContent = (lines || []).join("\n");
      $("out").hidden = !(lines && lines.length);
      $("hint").hidden = state !== "error";
      if (state === "error") { clearInterval(timer); $("elapsed").textContent = ""; }
    },
  });
})();
