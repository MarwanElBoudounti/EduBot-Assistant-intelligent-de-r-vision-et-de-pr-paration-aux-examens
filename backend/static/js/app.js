(function () {
  const sidebar = document.querySelector("[data-sidebar]");
  const toggle = document.querySelector("[data-sidebar-toggle]");
  if (toggle && sidebar) {
    toggle.addEventListener("click", function () {
      if (window.matchMedia("(max-width: 960px)").matches) {
        sidebar.classList.toggle("open");
      } else {
        sidebar.classList.toggle("collapsed");
      }
    });
  }
  document.querySelectorAll("[data-menu]").forEach(function (menu) {
    const button = menu.querySelector("button");
    button.addEventListener("click", function () {
      menu.classList.toggle("open");
    });
  });
  const themeButton = document.querySelector("[data-theme-toggle]");
  if (themeButton) {
    themeButton.addEventListener("click", function () {
      const dark = document.documentElement.classList.toggle("dark");
      localStorage.setItem("edubot-theme", dark ? "dark" : "light");
    });
  }
  const path = window.location.pathname;
  let current = null;
  document.querySelectorAll(".sidebar .nav-link").forEach(function (link) {
    const href = link.getAttribute("href");
    if (!href) return;
    const matches = path === href || (href.length > 1 && path.startsWith(href));
    if (matches && (!current || href.length > current.getAttribute("href").length)) current = link;
  });
  if (current) current.classList.add("active");
  document.querySelectorAll("dialog[data-confirm]").forEach(function (dialog) {
    const opener = document.querySelector("[data-open-dialog='" + dialog.id + "']");
    if (opener) opener.addEventListener("click", function () { dialog.showModal(); });
    dialog.querySelectorAll("[data-close-dialog]").forEach(function (button) {
      button.addEventListener("click", function () { dialog.close(); });
    });
  });
})();
