(function () {
  var header = document.querySelector(".site-header");
  var toggle = document.querySelector(".menu-toggle");

  if (toggle && header) {
    toggle.addEventListener("click", function () {
      var open = header.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  document.querySelectorAll(".menu-item > button").forEach(function (button) {
    button.addEventListener("click", function () {
      if (window.matchMedia("(max-width: 980px)").matches) {
        button.parentElement.classList.toggle("is-open");
      }
    });
  });

  var counters = document.querySelectorAll("[data-count]");
  if (counters.length && "IntersectionObserver" in window) {
    var started = false;
    var observer = new IntersectionObserver(function (entries) {
      if (!entries.some(function (entry) { return entry.isIntersecting; }) || started) return;
      started = true;
      counters.forEach(animate);
    }, { threshold: 0.4 });
    observer.observe(counters[0].closest(".stats") || counters[0]);
  } else {
    counters.forEach(function (el) { el.textContent = format(el.dataset.count, el.dataset.delimiter); });
  }

  function animate(el) {
    var target = Number(el.dataset.count);
    var delimiter = el.dataset.delimiter || "";
    var start = performance.now();
    var duration = 1600;
    function frame(now) {
      var progress = Math.min(1, (now - start) / duration);
      var value = Math.round(target * (1 - Math.pow(1 - progress, 3)));
      el.textContent = format(value, delimiter);
      if (progress < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  function format(value, delimiter) {
    var text = String(value);
    if (!delimiter) return text;
    return text.replace(/\B(?=(\d{3})+(?!\d))/g, delimiter);
  }

  var form = document.querySelector(".form");
  if (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var note = form.querySelector(".note");
      if (note) note.classList.add("is-visible");
    });
  }
})();
