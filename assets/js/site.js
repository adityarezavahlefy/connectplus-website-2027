/* ConnectPlus, interaction & motion controller
   Mobile navigation, scroll reveals, staggered mockups, carousel,
   insights filter, contact form. No animation libraries. */

(function () {
  "use strict";

  /* Signals the inline guard in <head> that motion is wired up. */
  window.__cpMotion = true;

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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
     them. Stagger is computed per parent so rows cascade naturally. */
  var revealItems = document.querySelectorAll(".reveal");

  if (revealItems.length) {
    if (reduceMotion || !("IntersectionObserver" in window)) {
      Array.prototype.forEach.call(revealItems, function (el) {
        el.classList.add("is-in");
      });
    } else {
      var seen = new Map();
      Array.prototype.forEach.call(revealItems, function (el) {
        var parent = el.parentElement;
        var index = seen.get(parent) || 0;
        el.style.transitionDelay = Math.min(index, 4) * 70 + "ms";
        seen.set(parent, index + 1);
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
      timer = window.setInterval(function () { show(index + 1); }, 4400);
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
})();
