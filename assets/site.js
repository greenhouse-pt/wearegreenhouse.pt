// Comportamentos do site estático: menu móvel, acordeões e formulário de contacto.
(function () {
  "use strict";

  var CONTACT_EMAIL = "geral@greenhouse-edu.pt";

  // --- Menu móvel ---
  var burgers = document.querySelectorAll(".header-burger-btn");
  function setMenu(open) {
    document.body.classList.toggle("header--menu-open", open);
    burgers.forEach(function (btn) {
      btn.classList.toggle("burger--active", open);
      btn.setAttribute("aria-expanded", String(open));
      var openTitle = btn.querySelector(".js-header-burger-open-title");
      var closeTitle = btn.querySelector(".js-header-burger-close-title");
      if (openTitle) openTitle.hidden = open;
      if (closeTitle) closeTitle.hidden = !open;
    });
  }
  burgers.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setMenu(!document.body.classList.contains("header--menu-open"));
    });
  });
  document.querySelectorAll(".header-menu a").forEach(function (a) {
    a.addEventListener("click", function () { setMenu(false); });
  });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setMenu(false);
  });
  window.addEventListener("resize", function () {
    if (window.innerWidth > 799) setMenu(false);
  });

  // O menu sobreposto começa logo abaixo do cabeçalho.
  function placeMenu() {
    var header = document.querySelector("#header");
    var menu = document.querySelector(".header-menu");
    if (header && menu) menu.style.paddingTop = header.offsetHeight + "px";
  }
  placeMenu();
  window.addEventListener("resize", placeMenu);

  // --- Acordeões ---
  document.querySelectorAll(".accordion-items-container").forEach(function (list) {
    var multiple = list.getAttribute("data-should-allow-multiple-open-items") === "true";
    var buttons = list.querySelectorAll(".accordion-item__click-target");

    function setItem(btn, open) {
      var panel = document.getElementById(btn.getAttribute("aria-controls"));
      btn.setAttribute("aria-expanded", String(open));
      if (panel) panel.classList.toggle("accordion-item__dropdown--open", open);
    }

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var open = btn.getAttribute("aria-expanded") !== "true";
        if (open && !multiple) {
          buttons.forEach(function (other) { if (other !== btn) setItem(other, false); });
        }
        setItem(btn, open);
      });
    });
  });

  // --- Formulário de contacto: abre o programa de email com a mensagem preenchida ---
  document.querySelectorAll("form.react-form-contents").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var value = function (sel) {
        var el = form.querySelector(sel);
        return el ? el.value.trim() : "";
      };
      var first = value('input[name="fname"]');
      var last = value('input[name="lname"]');
      var phone = value('input[autocomplete="tel-national"]');
      var emailEl = form.querySelector('input[type="email"]');
      var messageEl = form.querySelector("textarea");
      var email = emailEl ? emailEl.value.trim() : "";
      var message = messageEl ? messageEl.value.trim() : "";

      var invalid = null;
      [
        [form.querySelector('input[name="fname"]'), first],
        [form.querySelector('input[name="lname"]'), last],
        [emailEl, /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) ? email : ""],
        [messageEl, message],
      ].forEach(function (pair) {
        if (!pair[0]) return;
        var bad = !pair[1];
        pair[0].setAttribute("aria-invalid", String(bad));
        if (bad && !invalid) invalid = pair[0];
      });
      if (invalid) {
        invalid.focus();
        return;
      }

      var body =
        message + "\n\n—\n" + first + " " + last + "\n" + email + (phone ? "\n" + phone : "");
      window.location.href =
        "mailto:" + CONTACT_EMAIL +
        "?subject=" + encodeURIComponent("Website contact — " + first + " " + last) +
        "&body=" + encodeURIComponent(body);
    });
  });
})();
