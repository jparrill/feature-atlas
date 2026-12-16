(function () {
  "use strict";

  var prefix = window.APP_PREFIX || "";

  function $(sel) { return document.querySelector(sel); }

  function show(el, on) { el.hidden = !on; }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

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
    show($("#activity"), false);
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

  var TARGET_LABELS = {
    ok: "objetivo compatible",
    missing: "objetivo ausente",
    mismatch: "discrepancia de release",
    multi: "múltiples objetivos",
    unknown: "objetivo no verificable"
  };

  var DELIVERY_LABELS = {
    delivered: "entregada",
    pending_jira: "pendiente de Jira",
    pending_pr: "entrega pendiente",
    branch_incompatible: "rama incompatible",
    backport_pending: "backport pendiente",
    without_pr: "terminada (sin PR)",
    unverifiable: "no verificable"
  };

  var FILTER_LABELS = {
    missing_targets: "Objetivos ausentes",
    blocked: "Bloqueados",
    unmerged_prs: "PRs sin fusionar"
  };

  var IND_STATE_LABELS = {
    ok: "calculable",
    no_tasks: "Sin tareas computables"
  };

  function percentLabel(p) {
    if (p === null || p === undefined) return "—";
    return p + "%";
  }

  function indicatorText(label, ind) {
    if (!ind) return "";
    if (ind.state === "no_tasks") {
      return label + ": " + IND_STATE_LABELS.no_tasks;
    }
    return label + ": " + ind.completed + "/" + ind.total +
      " (" + percentLabel(ind.percent) + ")";
  }

  function renderProgress(data) {
    var section = $("#progress");
    if (!section) return;
    var prog = data.progress;
    if (!prog) { section.hidden = true; return; }
    section.hidden = false;
    // Global line.
    var g = $("#progress-global");
    g.textContent = "Global (tareas hoja): " +
      (prog.global.state === "no_tasks"
        ? "Sin tareas computables"
        : prog.global.completed + "/" + prog.global.total +
          " (" + percentLabel(prog.global.percent) + ")");
    var bar = $("#progress-bar");
    show(bar, prog.global.total > 0);
    if (prog.global.total) {
      bar.max = prog.global.total;
      bar.value = prog.global.completed;
    }
    var ul = $("#progress-by-type");
    ul.textContent = "";
    Object.keys(prog.by_type).forEach(function (t) {
      var ind = prog.by_type[t];
      var li = document.createElement("li");
      li.dataset.type = t;
      li.textContent = indicatorText(t, ind);
      ul.appendChild(li);
    });
    // Own state: epics and initiatives, distinguishable from descendants.
    var own = $("#progress-own");
    own.textContent = "Finalización propia — Épicas: " +
      (prog.own_state.epics.state === "no_tasks" ? "Sin épicas"
        : prog.own_state.epics.completed + "/" + prog.own_state.epics.total) +
      " · Iniciativas: " +
      (prog.own_state.initiatives.state === "no_tasks" ? "Sin iniciativas"
        : prog.own_state.initiatives.completed + "/" + prog.own_state.initiatives.total);
    // Review: unknown types/statuses flagged, never silent.
    var rev = $("#progress-review");
    if (prog.review && prog.review.length) {
      rev.hidden = false;
      rev.querySelector("summary").textContent = "Pendiente de revisión (" + prog.review.length + ")";
      var missing = new Set((data.map?.initiatives || []).filter(i => i.error).map(i => i.key));
      rev.querySelector("ul").innerHTML = prog.review.map(function (r) {
        var reason = missing.has(r.key) ? "No se pudo leer en Jira" :
          r.reason === "unknown_type" ? "Tipo sin clasificar" : "Estado sin clasificar";
        return "<li>" + esc(r.key) + " · " + reason + "</li>";
      }).join("");
    } else {
      rev.hidden = true;
    }
    // Explanation.
    $("#progress-explanation").textContent = prog.global.explanation || "";
  }

  function renderAttention(data) {
    var section = $("#attention");
    if (!section) return;
    var att = data.attention;
    if (!att) { section.hidden = true; return; }
    section.hidden = false;
    // One row per filter: label + count + the results with context.
    var container = $("#attention-filters");
    var expanded = new Set(Array.from(container.querySelectorAll("details[open]"), d => d.dataset.filter));
    container.textContent = "";
    Object.keys(FILTER_LABELS).forEach(function (name) {
      var rows = att[name] || [];
      var detail = document.createElement("details");
      detail.className = "attention-filter";
      detail.dataset.filter = name;
      detail.open = expanded.has(name);
      var summary = document.createElement("summary");
      var noGitHub = name === "unmerged_prs" && !rows.length &&
        !data.sync.sources?.github?.last_ok_at;
      summary.textContent = FILTER_LABELS[name] + (noGitHub ? " · Sin verificar" : " (" + rows.length + ")");
      detail.appendChild(summary);
      if (rows.length) {
        var ul = document.createElement("ul");
        ul.className = "attention-list";
        rows.forEach(function (r) {
          var li = document.createElement("li");
          li.dataset.key = r.key;
          var ctx = (r.context || []).join(" › ");
          var label = "";
          if (name === "unmerged_prs" && r.pr) {
            label = r.pr.repo + "#" + r.pr.number + " (" +
              (r.pr.state === "draft" ? "borrador"
               : r.pr.state === "open" ? "abierto"
               : r.pr.state === "closed" ? "cerrado sin fusionar"
               : r.pr.state) + ")";
          }
          li.innerHTML =
            '<a class="key" href="' + esc((r.pr && r.pr.url) ||
              "https://jira.svc.redhat.com/browse/" + r.key) +
              '" target="_blank" rel="noopener">' +
              esc(label || r.key) + "</a>" +
            '<span class="attention-reason">' + esc(r.reason || "") + "</span>" +
            (ctx ? '<span class="attention-context">' + esc(ctx) + "</span>" : "");
          ul.appendChild(li);
        });
        detail.appendChild(ul);
      } else {
        var message = document.createElement("p");
        message.textContent = noGitHub ? "GitHub aún no se ha verificado." : "Sin coincidencias en el mapa actual.";
        detail.appendChild(message);
      }
      container.appendChild(detail);
    });
  }

  function targetsLabel(t) {
    if (!t) return "";
    var label = TARGET_LABELS[t.state] || t.state;
    if (t.state === "multi") {
      label += t.includes_project ? " (incluye el objetivo del proyecto)"
                                  : " (no incluye el objetivo del proyecto)";
    }
    if (t.values && t.values.length) label += ": " + t.values.join(", ");
    return label;
  }

  function issueRow(node, path, kind, existing) {
    var li = existing || document.createElement("li");
    li.className = "node" + (node.manual ? " manual" : "");
    li.dataset.key = node.key;
    var kids = (node.children || []).concat(node.related || []);
    var prs = node.prs || [];
    var open = openState.has(path);
    var html = '<div class="issue-row">';
    if (kids.length || prs.length) {
      html += '<button type="button" class="toggle" data-toggle="' + esc(node.key) +
        '" data-path="' + esc(path) + '" aria-expanded="' + open +
        '" aria-label="Mostrar detalles de ' + esc(node.key) + '">▸</button>';
    }
    html += node.url ? '<a class="key" href="' + esc(node.url) + '" target="_blank" rel="noopener">' +
      esc(node.key) + "</a>" : '<span class="key">' + esc(node.key) + "</span>";
    html += '<span class="title">' + esc(node.title || node.error || "Sin título") + "</span>";
    html += '<div class="issue-meta">';
    if (node.type) html += '<span class="type">' + esc(node.type) + "</span>";
    if (node.status) html += '<span class="status">' + esc(node.status) + "</span>";
    var tl = targetsLabel(node.targets);
    if (tl && !node.error) html += '<span class="targets" data-target="' + esc(node.targets.state) + '">' + esc(tl) + "</span>";
    if (kind) html += '<span class="kind">' + esc(kind) + "</span>";
    if (node.manual) html += '<span class="manual-tag">manual</span>';
    if (!node.error && window.__delivery && window.__delivery[node.key]) {
      var dv = window.__delivery[node.key];
      html += '<span class="delivery delivery-' + esc(dv.state) +
        '" data-delivery="' + esc(dv.state) + '" title="' +
        esc(dv.reasons && dv.reasons.length
            ? dv.reasons.map(function (r) { return r.reason; }).join("; ")
            : "") + '">' +
        esc(DELIVERY_LABELS[dv.state] || dv.state) + "</span>";
    }
    (node.blockers || []).forEach(function (b) {
      html += '<span class="blocker">bloqueado por <a href="' + esc(b.url || "") +
        '" target="_blank" rel="noopener">' + esc(b.key) + "</a> (" +
        esc(b.status || "estado desconocido") + ", " + esc(b.reason) + ")</span>";
    });
    if (node.error) html += '<span class="error-text">' +
      (/404/.test(node.error) ? "Revisar acceso o clave en Jira" : "No se pudo verificar en Jira") + '</span>';
    li.innerHTML = html + "</div></div>";
    if (kids.length || prs.length) {
      var ul = document.createElement("ul");
      ul.className = "subtree";
      ul.hidden = !open;
      prs.forEach(function (pr) { ul.appendChild(prRow(pr)); });
      kids.forEach(function (child) {
        var label = {doc: "documentación relacionada", relates: "relacionado", split: "división"};
        ul.appendChild(issueRow(child, path + "/" + child.key, label[child.kind]));
      });
      li.appendChild(ul);
    }
    return li;
  }

  // Builds one PR row. Carries identity, branch, one of the four states and
  // the available review/CI/conflict/block signals (absent => not shown as OK).
  function prRow(pr) {
    var li = document.createElement("li");
    li.className = "node pr-node " + pr.state;
    li.dataset.pr = pr.repo + "#" + pr.number;
    var stateLabels = { draft: "borrador", open: "abierto",
                        merged: "fusionado", closed: "cerrado sin fusionar" };
    var html = "";
    html += '<span class="pr-badge">PR</span>';
    html += '<a class="key" href="' + esc(pr.url || "") + '" target="_blank" rel="noopener">' +
      esc(pr.repo) + "#" + esc(pr.number) + "</a>";
    html += '<span class="title">' + esc(pr.title || "") + "</span>";
    html += '<span class="pr-state">' + esc(stateLabels[pr.state] || pr.state) + "</span>";
    if (pr.base_ref) html += '<span class="pr-branch">→ ' + esc(pr.base_ref) + "</span>";
    (pr.provenance || []).forEach(function (p) {
      html += '<span class="provenance">' +
        (p === "dev_link" ? "enlace explícito" : "descubierta por texto") +
        "</span>";
    });
    // Review signal (only when available).
    if (pr.review && pr.review.decision) {
      html += '<span class="pr-review">revisión: ' + esc(pr.review.decision) + "</span>";
    }
    // CI signal (only when available).
    if (pr.checks && pr.checks.statuses) {
      var st = pr.checks.statuses;
      if (st.failure) html += '<span class="pr-ci fail">CI fallida (' + st.failure + ")</span>";
      else if (st.success) html += '<span class="pr-ci ok">CI en verde</span>';
    }
    // Conflict signal.
    if (pr.conflict === true) html += '<span class="pr-conflict">conflictos</span>';
    // Blockers.
    (pr.blockers || []).forEach(function (b) {
      html += '<span class="blocker">' + esc(b.reason) + "</span>";
    });
    li.innerHTML = html;
    return li;
  }

  // The same issue can occur on different branches.
  var openState = new Set();

  var snapshot;
  function render(data) {
    snapshot = JSON.stringify(data);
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
    var initiatives = data.map && data.map.initiatives;
    if (!initiatives || !initiatives.length)
      ul.textContent = "";
    state.classList.remove("error");
    show($("#retry-sync"), false);
    show($("#manual-refresh"), true);
    renderFreshness(data.sync);

    var counts = $("#scope-counts");
    if (data.counts) {
      counts.textContent = "Alcance: " + data.counts.scope_total +
        " · Relacionados (fuera de alcance): " + data.counts.related_total;
    } else {
      counts.textContent = "";
    }

    renderProgress(data);
    window.__delivery = data.delivery || null;
    renderAttention(data);

    if (data.sync.state === "syncing") {
      state.textContent = "Pendiente de verificación";
    } else if (data.sync.state === "error" && !data.map) {
      state.textContent = "No se pudieron verificar las iniciativas. " +
        (data.sync.last_error || "Reintenta la consulta.");
      state.classList.add("error");
      show($("#retry-sync"), true);
      show($("#manual-refresh"), false);
      data.items.forEach(function (i) {
        var li = document.createElement("li");
        li.innerHTML = '<span class="key">' + esc(i.key) + "</span> " +
          '<span class="status">' + esc(i.error || "error") + "</span>";
        ul.appendChild(li);
      });
    } else if (data.sync.state === "stale") {
      state.textContent = "Mostrando el último mapa disponible.";
    } else if (data.sync.state === "partial" || data.sync.state === "error") {
      state.textContent = "Actualización parcial · Se conservan los últimos datos disponibles.";
      state.classList.add("error");
    } else {
      state.textContent = "Mapa disponible";
    }
    if (data.map || data.sync.state === "ok") {
      if (initiatives && initiatives.length) {
        initiatives.forEach(function (init, index) {
          var current = ul.children[index];
          var existing = current && current.dataset.key === init.key ? current : null;
          var row = issueRow(init, init.key, null, existing);
          if (!current) ul.appendChild(row);
          else if (!existing) ul.replaceChild(row, current);
        });
        while (ul.children.length > initiatives.length) ul.lastElementChild.remove();
      } else {
        data.items.forEach(function (i) {
          var li = document.createElement("li");
          if (i.error) {
            li.innerHTML = '<span class="key">' + esc(i.key) + '</span> <span class="status">' +
              esc(i.error) + "</span>";
          } else {
            li.innerHTML = '<a class="key" href="' + esc(i.url) + '" target="_blank" rel="noopener">' +
              esc(i.key) + '</a><span class="title">' + esc(i.title || "") +
              '</span><span class="status">' + esc(i.status || "") + "</span>";
          }
          ul.appendChild(li);
        });
      }
    }
  }

  function freshnessLabel(name, src) {
    if (!src) return "";
    if (src.configured === false) return name + " · Sin configurar";
    var bits = [name];
    if (src.last_ok_at) {
      bits.push("última consulta: " + new Date(src.last_ok_at).toLocaleString("es-ES",
        {dateStyle: "short", timeStyle: "short"}));
    } else if (!src.error) {
      bits.push("aún no verificado");
    }
    if (src.error) {
      bits.push(src.error.replace(/^Jira respondió /, "Respuesta "));
    } else if (src.state === "stale") {
      bits.push("antiguo");
    } else if (src.state === "ok") {
      bits.push("al día");
    }
    return bits.join(" · ");
  }

  function renderFreshness(sync) {
    var el = $("#source-freshness");
    if (!el) return;
    var src = (sync && sync.sources) || {};
    var parts = [];
    ["jira", "github"].forEach(function (id) {
      if (!src[id]) return;
      var name = id === "jira" ? "Jira" : "GitHub";
      var status = src[id].configured === false ? "disabled" : src[id].error ? "error" : src[id].state;
      parts.push('<span data-state="' + esc(status) + '">' + esc(freshnessLabel(name, src[id])) + "</span>");
    });
    el.innerHTML = parts.join("");
  }

  var pending = false;
  var running = false;
  var timer, generation = 0;
  var stepLabels = {running: "En curso", pending: "Pendiente", done: "Listo",
    partial: "Incompleto", failed: "Error", disabled: "Sin configurar", blocked: "Sin datos"};

  function stepLabel(id, step) {
    if (id === "jira") {
      if (step.detail === "account") return "Comprobando el acceso a Jira";
      if (step.key) return "Consultando Jira · " + step.key;
      return step.count == null ? "Consultar Jira" : "Jira · " + step.count + " tickets leídos";
    }
    if (id === "github") {
      if (step.current) return (step.detail === "reviews" ? "Revisando PRs" : "Buscando PRs") +
        " en GitHub · " + step.current + " de " + step.total;
      return step.count == null ? "Consultar GitHub" : "GitHub · " + step.count + " PRs encontrados";
    }
    return step.state === "running" ? "Preparando el mapa" : "Mapa del trabajo";
  }

  function setBusy(busy) {
    $("#manual-refresh").disabled = $("#retry-sync").disabled = busy;
    $("#manual-refresh").textContent = busy ? "Actualizando…" : "Actualizar";
    $("#retry-sync").textContent = busy ? "Reintentando…" : "Reintentar consulta";
    $("#sync-panel").classList.toggle("refreshing", busy);
    $("#new-project").disabled = pending;
    $("#release-form button").disabled = $("#add-ref-form button").disabled = pending;
  }

  function renderActivity(steps) {
    var panel = $("#activity");
    var current = Object.keys(steps).find(id => steps[id].state === "running");
    if (pending && !current) return;
    if (!!current !== running) panel.open = !!current;
    running = !!current;
    setBusy(running || pending);
    show(panel, Object.keys(steps).length > 0);
    var failed = Object.values(steps).some(step => step.state === "failed");
    var label = current ? "Sincronización en curso · " + ({jira: "Jira", github: "GitHub", map: "Mapa"})[current] :
      failed ? "La actualización se interrumpió" : "Última actualización";
    if ($("#activity-label").textContent !== label) $("#activity-label").textContent = label;
    $("#activity-steps").innerHTML = Object.entries(steps).map(function ([id, step]) {
      return '<li data-state="' + esc(step.state) + '"><strong>' + esc(stepLabels[step.state]) +
        "</strong>" + esc(stepLabel(id, step)) + "</li>";
    }).join("");
  }

  // Only poll progress while the server is working. Reading the cached map
  // must never enqueue another refresh.
  function schedule(delay) {
    clearTimeout(timer);
    var ticket = ++generation;
    timer = setTimeout(async function () {
      try {
        if (document.hidden || (!pending && $("#project-view").hidden)) return;
        var response = await fetch(prefix + "/api/activity", {cache: "no-store"});
        if (!response.ok) throw new Error();
        var steps = await response.json();
        if (ticket !== generation || (!pending && $("#project-view").hidden)) return;
        renderActivity(steps);
        if (pending || running) return;
        response = await fetch(prefix + "/api/projects?cached=1", {cache: "no-store"});
        if (!response.ok) return;
        var data = await response.json();
        if (ticket === generation && !$("#project-view").hidden &&
            JSON.stringify(data) !== snapshot) render(data);
      } catch (_) {
        if (ticket === generation && (pending || running)) {
          $("#activity-label").textContent = "Sin conexión con el servidor · Reintentando…";
        }
      } finally {
        if (ticket === generation) schedule(pending || running ? 1200 : 5000);
      }
    }, delay);
  }

  async function submit(path, form) {
    if (pending) return;
    clearErrors();
    pending = true;
    setBusy(true);
    var panel = $("#activity");
    (form || $("#sync-panel")).appendChild(panel);
    running = false;
    panel.open = false;
    $("#activity-label").textContent = "Iniciando actualización…";
    $("#activity-steps").textContent = "";
    show(panel, true);
    schedule(250);
    try {
      var response = await fetch(prefix + path, {
        method: "POST", body: form ? new URLSearchParams(new FormData(form)) : null
      });
      var data = await response.json();
      if (!response.ok) {
        if (!data.errors) throw new Error();
        renderErrors(data.errors);
        return;
      }
      if (form === $("#add-ref-form")) form.elements.reference.value = "";
      render(data);
    } catch (_) {
      if (form) renderErrors([{field: form.id === "release-form" ? "name" : "reference",
        message: "No se pudo confirmar la actualización."}]);
      else $("#sync-state").textContent = "No se pudo confirmar la actualización.";
    } finally {
      pending = false;
      $("#sync-panel").appendChild(panel);
      show(panel, false);
      setBusy(running);
      schedule(0);
    }
  }

  function wireToggle() {
    $("#initiatives").addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-toggle]");
      if (!btn) return;
      var path = btn.dataset.path;
      var li = btn.closest("li.node");
      var ul = li ? li.querySelector(":scope > ul.subtree") : null;
      if (!ul) return;
      var open = ul.hidden;
      ul.hidden = !open;
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      if (open) openState.add(path);
      else openState.delete(path);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    $("#new-project").addEventListener("click", showForm);
    $("#empty-new").addEventListener("click", showForm);
    var doRetry = function () { submit("/api/retry"); };
    $("#retry-sync").addEventListener("click", doRetry);
    var manual = $("#manual-refresh");
    if (manual) manual.addEventListener("click", doRetry);
    document.getElementById("release-form").addEventListener("submit", function (ev) {
      ev.preventDefault();
      submit("/api/releases", ev.target);
    });
    document.getElementById("add-ref-form").addEventListener("submit", function (ev) {
      ev.preventDefault();
      submit("/api/add-reference", ev.target);
    });
    wireToggle();
    fetch(prefix + "/api/projects", {cache: "no-store"})
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if ($("#project-form").hidden) render(data);
        schedule(0);
      })
      .catch(function () { $("#empty-state p").textContent = "No se pudo cargar el proyecto."; });
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) schedule(0);
    });
  });
})();
