document.addEventListener("DOMContentLoaded", function () {
  "use strict";

  var WHATSAPP_NUMBER = "917888000266";

  /* ---------- Mobile menu ---------- */
  var menuToggle = document.getElementById("menuToggle");
  var mobileMenu = document.getElementById("mobileMenu");

  function setMenu(open) {
    if (!menuToggle || !mobileMenu) return;
    mobileMenu.classList.toggle("hidden", !open);
    menuToggle.setAttribute("aria-expanded", open ? "true" : "false");
    var icon = menuToggle.querySelector(".material-symbols-outlined");
    if (icon) icon.textContent = open ? "close" : "menu";
  }

  if (menuToggle && mobileMenu) {
    menuToggle.addEventListener("click", function () {
      setMenu(mobileMenu.classList.contains("hidden"));
    });
    mobileMenu.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        setMenu(false);
      });
    });
  }

  /* ---------- Footer year ---------- */
  var year = document.getElementById("year");
  if (year) year.textContent = String(new Date().getFullYear());

  /* ---------- Quote form -> WhatsApp ---------- */
  var quoteForm = document.querySelector("form#quoteForm");
  if (quoteForm) {
    quoteForm.addEventListener("submit", function (e) {
      e.preventDefault();

      function field(name) {
        var el = quoteForm.elements.namedItem(name);
        return el && "value" in el ? el : null;
      }
      function val(name) {
        var el = field(name);
        return el ? String(el.value).trim() : "";
      }

      var required = ["name", "phone"];
      for (var i = 0; i < required.length; i++) {
        if (!val(required[i])) {
          var el = field(required[i]);
          if (el) el.focus();
          return;
        }
      }

      var lines = [
        "Hello Seva Fencing, I would like a fencing quote.",
        "Name: " + val("name"),
        "Phone: " + val("phone")
      ];
      if (val("service")) lines.push("Fencing type: " + val("service"));
      if (val("location")) lines.push("Location: " + val("location"));
      if (val("length")) lines.push("Approx. length: " + val("length") + " ft");
      if (val("message")) lines.push("Details: " + val("message"));
      if (val("source")) lines.push("Seen on: " + val("source"));

      var url = "https://wa.me/" + WHATSAPP_NUMBER + "?text=" + encodeURIComponent(lines.join("\n"));
      window.open(url, "_blank", "noopener,noreferrer");
      quoteForm.reset();
    });
  }

  /* ---------- Gallery filter ---------- */
  var filters = document.getElementById("galleryFilters");
  var grid = document.getElementById("galleryGrid");
  var ACTIVE_CLASSES = ["bg-primary", "text-[#0A2540]"];

  if (filters && grid) {
    var filterButtons = filters.querySelectorAll("[data-filter]");
    filterButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var filter = btn.getAttribute("data-filter");
        grid.querySelectorAll("[data-category]").forEach(function (card) {
          var show = filter === "all" || card.getAttribute("data-category") === filter;
          card.classList.toggle("hidden", !show);
        });
        filterButtons.forEach(function (b) {
          ACTIVE_CLASSES.forEach(function (c) { b.classList.remove(c); });
          b.setAttribute("aria-pressed", "false");
        });
        ACTIVE_CLASSES.forEach(function (c) { btn.classList.add(c); });
        btn.setAttribute("aria-pressed", "true");
      });
    });
  }

  /* ---------- Lightbox ---------- */
  var lightboxItems = document.querySelectorAll("[data-lightbox]");
  if (lightboxItems.length) {
    var overlay = null;
    var overlayImg = null;
    var current = [];
    var index = 0;
    var lastFocus = null;

    function imageSrc(el) {
      if (el.tagName === "IMG") return el.currentSrc || el.src;
      var bg = window.getComputedStyle(el).backgroundImage || "";
      var match = bg.match(/url\(["']?(.*?)["']?\)/);
      return match ? match[1] : "";
    }

    function imageAlt(el) {
      return el.getAttribute("alt") || el.getAttribute("aria-label") || el.getAttribute("data-alt") || "";
    }

    // offsetParent is null for elements hidden by the gallery filter.
    function visibleItems() {
      return Array.prototype.filter.call(document.querySelectorAll("[data-lightbox]"), function (el) {
        return el.offsetParent !== null && imageSrc(el);
      });
    }

    function makeButton(label, text, css) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("aria-label", label);
      b.textContent = text;
      b.style.cssText =
        "position:absolute;background:rgba(28,31,38,.8);color:#F4F1EA;border:1px solid rgba(201,162,39,.6);" +
        "width:48px;height:48px;font-size:28px;line-height:1;cursor:pointer;display:flex;" +
        "align-items:center;justify-content:center;padding:0;font-family:Inter,sans-serif;" + css;
      return b;
    }

    function buildOverlay() {
      overlay = document.createElement("div");
      overlay.setAttribute("role", "dialog");
      overlay.setAttribute("aria-modal", "true");
      overlay.setAttribute("aria-label", "Image viewer");
      overlay.style.cssText =
        "position:fixed;top:0;right:0;bottom:0;left:0;background:rgba(5,26,46,.95);z-index:100;" +
        "display:none;align-items:center;justify-content:center;padding:64px 16px;box-sizing:border-box;";

      overlayImg = document.createElement("img");
      overlayImg.style.cssText =
        "max-width:100%;max-height:100%;object-fit:contain;box-shadow:0 10px 40px rgba(0,0,0,.5);";

      var closeBtn = makeButton("Close", "×", "top:16px;right:16px;");
      var prevBtn = makeButton("Previous image", "‹", "left:16px;top:50%;transform:translateY(-50%);");
      var nextBtn = makeButton("Next image", "›", "right:16px;top:50%;transform:translateY(-50%);");

      closeBtn.addEventListener("click", closeLightbox);
      prevBtn.addEventListener("click", function (e) { e.stopPropagation(); step(-1); });
      nextBtn.addEventListener("click", function (e) { e.stopPropagation(); step(1); });
      overlay.addEventListener("click", function (e) {
        if (e.target === overlay) closeLightbox();
      });

      overlay.appendChild(overlayImg);
      overlay.appendChild(closeBtn);
      overlay.appendChild(prevBtn);
      overlay.appendChild(nextBtn);
      overlay._nav = [prevBtn, nextBtn];
      overlay._close = closeBtn;
      document.body.appendChild(overlay);
    }

    function show() {
      var el = current[index];
      overlayImg.src = imageSrc(el);
      overlayImg.alt = imageAlt(el);
      var multi = current.length > 1;
      overlay._nav.forEach(function (b) { b.style.display = multi ? "flex" : "none"; });
    }

    function step(dir) {
      if (!current.length) return;
      index = (index + dir + current.length) % current.length;
      show();
    }

    function openLightbox(el) {
      if (!overlay) buildOverlay();
      current = visibleItems();
      index = current.indexOf(el);
      if (index < 0) {
        current = [el];
        index = 0;
      }
      lastFocus = document.activeElement;
      show();
      overlay.style.display = "flex";
      document.body.style.overflow = "hidden";
      overlay._close.focus();
    }

    function closeLightbox() {
      if (!overlay || overlay.style.display === "none") return;
      overlay.style.display = "none";
      overlayImg.removeAttribute("src");
      document.body.style.overflow = "";
      if (lastFocus && lastFocus.focus) lastFocus.focus();
    }

    lightboxItems.forEach(function (el) {
      el.style.cursor = "pointer";
      if (el.tagName !== "IMG" && !el.hasAttribute("tabindex")) el.setAttribute("tabindex", "0");
      el.addEventListener("click", function () { openLightbox(el); });
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openLightbox(el);
        }
      });
    });

    document.addEventListener("keydown", function (e) {
      if (!overlay || overlay.style.display === "none") return;
      if (e.key === "Escape") closeLightbox();
      else if (e.key === "ArrowLeft") step(-1);
      else if (e.key === "ArrowRight") step(1);
    });
  }

  /* ---------- Header shadow on scroll ---------- */
  var header = document.querySelector("header");
  if (header) {
    var updateShadow = function () {
      header.style.boxShadow = window.scrollY > 20 ? "0 6px 20px rgba(0,0,0,.35)" : "";
    };
    window.addEventListener("scroll", updateShadow, { passive: true });
    updateShadow();
  }
});
