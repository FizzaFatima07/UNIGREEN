// UniGreen intro: shows each scene for a moment, like the Figma prototype ("after delay → next").
(function () {
  var intro = document.getElementById("intro");
  if (!intro) return;
  var forced = /[?&]intro=1/.test(location.search);
  var seen = false;
  try { seen = sessionStorage.getItem("ug_intro_seen") === "1"; } catch (e) {}
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if ((seen || reduced) && !forced) { intro.remove(); return; }

  document.body.classList.add("intro-open");
  var scenes = intro.querySelectorAll(".scene");
  var times = [1700, 2200, 2600, 2800, 2600, 3000];   // milliseconds per scene
  var bar = document.getElementById("intro-bar");
  var dots = intro.querySelectorAll(".intro-dots i");
  var i = 0, timer = null;

  function show(n) {
    scenes.forEach(function (s, k) { s.classList.toggle("is-on", k === n); s.classList.toggle("is-past", k < n); });
    var story = n >= 2;                                        // the 4 story screens get the progress bar
    intro.classList.toggle("in-story", story);
    if (story) bar.style.width = ((n - 1) / 4 * 100) + "%";
    dots.forEach(function (d, k) { d.classList.toggle("on", k === Math.min(n, 2)); });
  }
  function next() {
    i += 1;
    if (i >= scenes.length) return finish();
    show(i);
    timer = setTimeout(next, times[i]);
  }
  function finish() {
    clearTimeout(timer);
    try { sessionStorage.setItem("ug_intro_seen", "1"); } catch (e) {}
    intro.classList.add("is-leaving");
    document.body.classList.remove("intro-open");
    setTimeout(function () { intro.remove(); }, 700);
  }
  document.getElementById("intro-skip").addEventListener("click", function (e) { e.stopPropagation(); finish(); });
  intro.addEventListener("click", function (e) { e.preventDefault(); clearTimeout(timer); next(); });  // click = next scene
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") finish(); });
  show(0);
  timer = setTimeout(next, times[0]);
})();
