/* ConnectPlus, interaction & motion controller
   Mobile navigation, scroll reveals, staggered mockups, carousel,
   insights filter, contact form. No animation libraries. */

(function () {
  "use strict";

  /* Signals the inline guard in <head> that motion is wired up. */
  window.__cpMotion = true;

  /* ?motion=on asks for the full animated version even when the system asks
     for less motion, so the page can be shown without changing a device
     setting. Otherwise a reduced-motion setting gets the softer tier: fades
     and a settled layout, with no travel, loops or counting. */
  var forceMotion = /[?&]motion=on\b/.test(window.location.search);
  var reduceMotion =
    window.matchMedia("(prefers-reduced-motion: reduce)").matches && !forceMotion;

  /* keep the switch on while moving between pages */
  if (forceMotion) {
    Array.prototype.forEach.call(
      document.querySelectorAll('a[href$=".html"], a[href="/"]'),
      function (link) {
        var href = link.getAttribute("href");
        if (!href || link.target) return;
        link.setAttribute(
          "href",
          href + (href.indexOf("?") === -1 ? "?motion=on" : "&motion=on")
        );
      }
    );
  }

  /* ---------- Mobile navigation ---------- */
  var toggle = document.getElementById("nav-toggle");
  var links = document.getElementById("nav-links");

  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    });

    links.addEventListener("click", function (event) {
      if (event.target.tagName === "A") {
        links.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.setAttribute("aria-label", "Open menu");
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && links.classList.contains("is-open")) {
        links.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  /* ---------- Current year ---------- */
  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  /* ---------- Scroll reveals ----------
     Elements reveal once and stay revealed; scrolling back up never replays
     them. Stagger is counted per section in reading order, so a whole section
     assembles top to bottom instead of every block popping at once. Under
     reduced motion the same observer runs; the stylesheet swaps the travel
     for a plain fade. */
  var revealItems = document.querySelectorAll(".reveal");

  if (revealItems.length) {
    if (!("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(revealItems, function (el) {
        el.classList.add("is-in");
      });
    } else {
      var seen = new Map();
      Array.prototype.forEach.call(revealItems, function (el) {
        var section = el.closest ? el.closest("section") : null;
        var index = seen.get(section) || 0;
        el.style.transitionDelay = Math.min(index, 6) * 110 + "ms";
        seen.set(section, index + 1);
      });

      var observer = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-in");
              observer.unobserve(entry.target);
            }
          });
        },
        { rootMargin: "0px 0px -8% 0px", threshold: 0.06 }
      );

      Array.prototype.forEach.call(revealItems, function (el) {
        observer.observe(el);
      });
    }
  }

  /* ---------- Staggered children inside interface mockups ---------- */
  Array.prototype.forEach.call(document.querySelectorAll("[data-stagger]"), function (group) {
    Array.prototype.forEach.call(group.children, function (child, i) {
      child.style.setProperty("--i", i);
    });
  });

  /* ---------- Carousel preview ----------
     Advances only while on screen and pauses on hover or focus. */
  Array.prototype.forEach.call(document.querySelectorAll(".carousel-stage"), function (stage) {
    var slides = stage.querySelectorAll(".carousel-slide");
    if (slides.length < 2) return;

    var dots = stage.parentElement.querySelectorAll(".carousel-dots i");
    var index = 0;
    var timer = null;

    var show = function (next) {
      slides[index].classList.remove("is-active");
      if (dots[index]) dots[index].classList.remove("is-active");

      index = (next + slides.length) % slides.length;

      slides[index].classList.add("is-active");
      if (dots[index]) dots[index].classList.add("is-active");
    };

    var start = function () {
      if (reduceMotion || timer) return;
      timer = window.setInterval(function () {
        if (reduceMotion) { stop(); return; }
        show(index + 1);
      }, 4400);
    };

    var stop = function () {
      window.clearInterval(timer);
      timer = null;
    };

    if ("IntersectionObserver" in window) {
      new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (entry.isIntersecting) start(); else stop();
          });
        },
        { threshold: 0.3 }
      ).observe(stage);
    } else {
      start();
    }

    stage.addEventListener("mouseenter", stop);
    stage.addEventListener("mouseleave", start);
    stage.addEventListener("focusin", stop);
    stage.addEventListener("focusout", start);
  });

  /* ---------- Process rail: draw with the reader ----------
     The rail line is a pure function of scroll position, so the marker a
     reader has reached is always the marker the line ends on. */
  var rails = document.querySelectorAll(".process-rail ol");

  if (rails.length) {
    if (reduceMotion || !("requestAnimationFrame" in window)) {
      Array.prototype.forEach.call(rails, function (rail) {
        rail.style.setProperty("--rail", "1");
        Array.prototype.forEach.call(rail.querySelectorAll(".rail-step"), function (step) {
          step.classList.add("is-drawn");
        });
      });
    } else {
      var railQueued = false;

      var drawRail = function () {
        railQueued = false;
        var readLine = window.innerHeight * 0.62;
        var frames = [];

        /* measure every rail and marker first, then write, so the frame never
           forces a layout read between two style writes */
        Array.prototype.forEach.call(rails, function (rail) {
          var box = rail.getBoundingClientRect();
          if (!box.height) return;

          var steps = rail.querySelectorAll(".rail-step");
          var tops = Array.prototype.map.call(steps, function (step) {
            var num = step.querySelector(".rail-num");
            return num ? num.getBoundingClientRect().top : Infinity;
          });

          frames.push({ rail: rail, top: box.top, height: box.height, steps: steps, tops: tops });
        });

        frames.forEach(function (frame) {
          var progress = (readLine - frame.top) / frame.height;
          progress = Math.max(0, Math.min(1, progress));
          frame.rail.style.setProperty("--rail", progress.toFixed(3));

          Array.prototype.forEach.call(frame.steps, function (step, i) {
            step.classList.toggle("is-drawn", frame.tops[i] < readLine);
          });
        });
      };

      var queueRail = function () {
        if (railQueued) return;
        railQueued = true;
        window.requestAnimationFrame(drawRail);
      };

      queueRail();
      window.addEventListener("scroll", queueRail, { passive: true });
      window.addEventListener("resize", queueRail);
    }
  }

  /* ---------- Key numbers: count up, then settle ----------
     Structural counts only (pillars, stages, boundaries), read from the
     markup so the displayed value always matches the page. Eased out, one
     number starting slightly after the last. */
  var counters = document.querySelectorAll("[data-count]");

  if (counters.length) {
    var countUp = function (el) {
      var target = parseInt(el.getAttribute("data-count"), 10);
      if (!isFinite(target)) return;

      var start = null;
      var tick = function (now) {
        if (start === null) start = now;
        var t = Math.min(1, (now - start) / 900);
        el.textContent = String(Math.round(target * (1 - Math.pow(1 - t, 3))));
        if (t < 1) window.requestAnimationFrame(tick);
        else el.textContent = String(target);
      };
      window.requestAnimationFrame(tick);
    };

    if (reduceMotion || !("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(counters, function (el) {
        el.textContent = el.getAttribute("data-count");
      });
    } else {
      var countObserver = new IntersectionObserver(
        function (entries) {
          entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            var el = entry.target;
            countObserver.unobserve(el);
            window.setTimeout(function () { countUp(el); }, parseInt(el.dataset.countDelay, 10) || 0);
          });
        },
        { threshold: 0.5 }
      );

      Array.prototype.forEach.call(counters, function (el, i) {
        el.dataset.countDelay = String(i * 140);
        el.textContent = "0";
        countObserver.observe(el);
      });
    }
  }

  /* ---------- Insights category filter ---------- */
  var filterRow = document.querySelector("[data-filter-row]");
  if (filterRow) {
    var chips = filterRow.querySelectorAll(".chip");
    var cards = document.querySelectorAll("[data-category]");

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var value = chip.getAttribute("data-filter");

        chips.forEach(function (c) {
          var active = c === chip;
          c.classList.toggle("is-active", active);
          c.setAttribute("aria-pressed", String(active));
        });

        cards.forEach(function (card) {
          var match = value === "all" || card.getAttribute("data-category") === value;
          card.style.display = match ? "" : "none";
          if (match) card.classList.add("is-in");
        });
      });
    });
  }

  /* ---------- Contact form ----------
     No back-end is configured. The form validates input and hands the
     completed enquiry to the visitor's email client via a mailto link.
     Replace CONTACT_EMAIL (or the submit block) with an endpoint when the
     site is connected to a form service. */
  var form = document.getElementById("contact-form");

  if (form) {
    var CONTACT_EMAIL = "hello@connectplus.com";
    var status = document.getElementById("form-status");

    var showError = function (input, message) {
      var field = input.closest(".field");
      if (!field) return;
      field.classList.add("has-error");
      input.setAttribute("aria-invalid", "true");
      var msg = field.querySelector(".error-msg");
      if (msg) msg.textContent = message;
    };

    var clearError = function (input) {
      var field = input.closest(".field");
      if (!field) return;
      field.classList.remove("has-error");
      input.removeAttribute("aria-invalid");
    };

    form.querySelectorAll("input, select, textarea").forEach(function (input) {
      input.addEventListener("input", function () { clearError(input); });
      input.addEventListener("change", function () { clearError(input); });
    });

    form.addEventListener("submit", function (event) {
      event.preventDefault();

      var valid = true;
      var firstInvalid = null;
      var data = {};

      Array.prototype.forEach.call(form.elements, function (input) {
        if (!input.name) return;
        var value = (input.value || "").trim();
        data[input.name] = value;

        if (input.hasAttribute("required") && !value) {
          showError(input, "This field is required.");
          valid = false;
          if (!firstInvalid) firstInvalid = input;
          return;
        }

        if (input.type === "email" && value && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value)) {
          showError(input, "Please enter a valid email address.");
          valid = false;
          if (!firstInvalid) firstInvalid = input;
        }
      });

      if (!valid) {
        if (firstInvalid) firstInvalid.focus();
        return;
      }

      var body = [
        "Name: " + data["full-name"],
        "Work email: " + data["work-email"],
        "Company: " + data["company"],
        "Website: " + (data["website"] || "not provided"),
        "Looking to improve: " + data["improve"],
        "",
        "Message:",
        data["message"] || "not provided"
      ].join("\n");

      var mailto =
        "mailto:" + CONTACT_EMAIL +
        "?subject=" + encodeURIComponent("ConnectPlus enquiry, " + data["company"]) +
        "&body=" + encodeURIComponent(body);

      window.location.href = mailto;

      if (status) {
        status.textContent =
          "Thank you, " + data["full-name"].split(" ")[0] +
          ". Your enquiry is ready in your email app, press send and it reaches us directly. If nothing opened, email " +
          CONTACT_EMAIL + ".";
        status.classList.add("is-visible");
        status.setAttribute("role", "status");
      }

      form.reset();
    });
  }

  /* ---------- Motion setting, switched on live ----------
     The full version is always on. If the system setting turns on reduce
     motion mid-session, switch to the softer tier and settle everything
     into its final state instead of leaving anything hidden or counting. */
  if (window.matchMedia) {
    var motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");

    var applyMotionPreference = function (event) {
      reduceMotion = event.matches && !forceMotion;
      document.documentElement.classList.toggle("reduce", reduceMotion);

      if (!reduceMotion) return;

      Array.prototype.forEach.call(revealItems, function (el) {
        el.classList.add("is-in");
      });

      Array.prototype.forEach.call(rails, function (rail) {
        rail.style.setProperty("--rail", "1");
        Array.prototype.forEach.call(rail.querySelectorAll(".rail-step"), function (step) {
          step.classList.add("is-drawn");
        });
      });

      Array.prototype.forEach.call(counters, function (el) {
        el.textContent = el.getAttribute("data-count");
      });
    };

    if (motionQuery.addEventListener) {
      motionQuery.addEventListener("change", applyMotionPreference);
    }
  }
})();
