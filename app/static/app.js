(function () {
  "use strict";

  var prefix = window.APP_PREFIX || "";

  function $(sel) { return document.querySelector(sel); }

  function show(el, on) { el.hidden = !on; }

  function clearErrors() {
    document.querySelectorAll("[data-error-for]").forEach(function (p) {
      p.hidden = true;
      p.textContent = "";
    });
  }

  function renderErrors(errors) {
    clearErrors();
    (errors || []).forEach(function (e) {
      var p = document.querySelector('[data-error-for="' + e.field + '"]');
      if (p) { p.textContent = e.message; p.hidden = false; }
    });
  }

  function showForm() {
    show($("#project-form"), true);
    show($("#project-view"), false);
    show($("#empty-state"), false);
    clearErrors();
    $("#f-name").focus();
  }

  function daysLabel(days) {
    if (days === null || days === undefined) return "—";
    if (days < 0) return Math.abs(days) + " días de retraso";
    if (days === 0) return "hoy";
    return days + " días restantes";
  }

  function render(data) {
    show($("#project-form"), false);
    show($("#empty-state"), false);
    if (!data.release) {
      show($("#project-view"), false);
      show($("#empty-state"), true);
      return;
    }
    show($("#project-view"), true);
    var h = data.header;
    $("#release-name").textContent = h.release;
    $("#m-branch-cut").textContent = h.branch_cut || "—";
    var nm = h.next_milestone;
    $("#m-next").textContent = nm ? nm.label + " (" + nm.date + ")" : "sin hitos configurados";
    $("#m-days").textContent = daysLabel(h.days_remaining);
    $("#m-source").textContent = h.source;

    var ms = h.milestones.map(function (m) {
      var overdue = m.date < new Date().toISOString().slice(0, 10);
      return '<span class="' + (overdue ? "overdue" : "") + '">' +
        m.label + " " + m.date + (overdue ? " (vencido)" : "") + "</span>";
    });
    $("#milestone-list").innerHTML = ms.join(" · ");

    var state = $("#sync-state");
    var ul = $("#initiatives");
    ul.textContent = "";
    state.classList.remove("error");
    show($("#retry-sync"), false);
    if (data.sync.state === "syncing") {
      state.textContent = "Sincronización en curso…";
    } else if (data.sync.state === "error") {
      state.textContent = "No se pudieron verificar las iniciativas. " +
        (data.sync.last_error || "Reintenta la consulta.");
      state.classList.add("error");
      show($("#retry-sync"), true);
      data.items.forEach(function (i) {
        var li = document.createElement("li");
        li.innerHTML = '<span class="key">' + i.key + "</span> " +
          '<span class="status">' + (i.error || "error") + "</span>";
        ul.appendChild(li);
      });
    } else {
      state.textContent = data.items.length
        ? data.sync.synced_at ? "Sincronizado " + data.sync.synced_at : "Iniciativas recuperadas"
        : "Sin iniciativas todavía";
      data.items.forEach(function (i) {
        var li = document.createElement("li");
        if (i.error) {
          li.innerHTML = '<span class="key">' + i.key + '</span> <span class="status">' +
            i.error + "</span>";
        } else {
          li.innerHTML = '<a class="key" href="' + i.url + '" target="_blank" rel="noopener">' +
            i.key + '</a><span class="title">' + (i.title || "") +
            '</span><span class="status">' + (i.status || "") + "</span>";
        }
        ul.appendChild(li);
      });
    }
  }

  function load() {
    fetch(prefix + "/api/projects", { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(render)
      .catch(function () {
        $("#sync-state").textContent = "No se pudo cargar el proyecto.";
      });
  }

  document.addEventListener("DOMContentLoaded", function () {
    $("#new-project").addEventListener("click", showForm);
    $("#empty-new").addEventListener("click", showForm);
    $("#retry-sync").addEventListener("click", function () {
      fetch(prefix + "/api/retry", { method: "POST" })
        .then(function (r) { return r.json(); })
        .then(render)
        .catch(function () { $("#sync-state").textContent = "El reintento falló."; });
    });
    document.getElementById("release-form").addEventListener("submit", function (ev) {
      ev.preventDefault();
      var form = ev.target;
      var payload = new URLSearchParams();
      payload.set("name", form.elements["name"].value);
      payload.set("branch_cut", form.elements["branch_cut"].value);
      payload.set("feature_freeze", form.elements["feature_freeze"].value);
      payload.set("code_freeze", form.elements["code_freeze"].value);
      payload.set("references", form.elements["references"].value);
      fetch(prefix + "/api/releases", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: payload.toString(),
      })
        .then(function (r) {
          return r.json().then(function (body) { return { ok: r.ok, body: body }; });
        })
        .then(function (res) {
          if (!res.ok) { renderErrors(res.body.errors); return; }
          showForm(); // hide form
          show($("#project-form"), false);
          render(res.body);
        })
        .catch(function () { renderErrors([{ field: "name", message: "Error de red" }]); });
    });
    load();
  });
})();
