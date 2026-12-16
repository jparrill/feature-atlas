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
    // By-type list.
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
      rev.textContent = "Pendiente de revisión: " +
        prog.review.map(function (r) {
          return r.key + " (" + r.reason + ")";
        }).join(", ");
    } else {
      rev.hidden = true;
      rev.textContent = "";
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
    container.textContent = "";
    Object.keys(FILTER_LABELS).forEach(function (name) {
      var rows = att[name] || [];
      var detail = document.createElement("details");
      detail.className = "attention-filter";
      detail.dataset.filter = name;
      var summary = document.createElement("summary");
      summary.textContent = FILTER_LABELS[name] + " (" + rows.length + ")";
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

  // Builds one issue row. `node` comes from the map API; `depth` indents the
  // row. The canonical link is always present, independent of expansion.
  function issueRow(node, depth, kind, existing) {
    var li = existing || document.createElement("li");
    li.className = "node" + (node.manual ? " manual" : "");
    li.dataset.key = node.key;
    var pad = ' style="padding-left:' + (depth * 1.25) + 'rem"';
    var html = "";
    html += '<button type="button" class="toggle" data-toggle="' + esc(node.key) +
      '" aria-expanded="false" aria-label="Expandir ' + esc(node.key) + '">▸</button>';
    html += '<a class="key" href="' + esc(node.url || "") + '" target="_blank" rel="noopener">' +
      esc(node.key) + "</a>";
    html += '<span class="title">' + esc(node.title || "") + "</span>";
    if (node.type) html += '<span class="type">' + esc(node.type) + "</span>";
    html += '<span class="status">' + esc(node.status || "") + "</span>";
    var tl = targetsLabel(node.targets);
    if (tl) html += '<span class="targets">' + esc(tl) + "</span>";
    if (kind) html += '<span class="kind">' + esc(kind) + "</span>";
    if (node.manual) html += '<span class="manual-tag">manual</span>';
    if (window.__delivery && window.__delivery[node.key]) {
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
    if (node.error) html += '<span class="error-text">' + esc(node.error) + "</span>";
    li.innerHTML = html;
    // Attach PRs (children of this node) as a nested subtree of PR rows.
    var prs = node.prs || [];
    if (prs.length) {
      var ul = document.createElement("ul");
      ul.className = "subtree prs";
      prs.forEach(function (pr) {
        ul.appendChild(prRow(pr, depth + 1));
      });
      li.appendChild(ul);
      // Mark the toggle so the subtree counts as expandable.
      var t = li.querySelector('[data-toggle]');
      if (t) t.dataset.hasPrs = "1";
    }
    return li;
  }

  // Builds one PR row. Carries identity, branch, one of the four states and
  // the available review/CI/conflict/block signals (absent => not shown as OK).
  function prRow(pr, depth) {
    var li = document.createElement("li");
    li.className = "node pr-node " + pr.state;
    li.dataset.pr = pr.repo + "#" + pr.number;
    var pad = ' style="padding-left:' + (depth * 1.25) + 'rem"';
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

  // Recursively renders a node's subtree as nested <ul> under `parentLi`.
  // Keeps a per-node open state so collapse/expand is stable across renders.
  function renderSubtree(node, parentEl, depth) {
    var kids = (node.children || []).concat(node.related || []);
    if (!kids.length) return;
    var ul = document.createElement("ul");
    ul.className = "subtree";
    ul.hidden = true;
    var anyOpen = false;
    kids.forEach(function (child) {
      var row = issueRow(child, depth + 1, child.kind === "doc" ?
        "documentación relacionada" : child.kind === "relates" ?
        "relacionado" : child.kind === "split" ? "división" : null);
      if (openState[child.key]) {
        ul.hidden = false;
        anyOpen = true;
      }
      ul.appendChild(row);
      renderSubtree(child, ul, depth + 1);
    });
    parentEl.appendChild(ul);
    if (anyOpen) {
      var t = parentEl.querySelector('[data-toggle="' + node.key + '"]');
      if (t) { t.textContent = "▾"; t.setAttribute("aria-expanded", "true"); }
    }
  }

  var openState = {};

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
      state.textContent = "Sincronización en curso…";
    } else if (data.sync.state === "error" && !data.map) {
      state.textContent = "No se pudieron verificar las iniciativas. " +
        (data.sync.last_error || "Reintenta la consulta.");
      state.classList.add("error");
      show($("#retry-sync"), true);
      data.items.forEach(function (i) {
        var li = document.createElement("li");
        li.innerHTML = '<span class="key">' + esc(i.key) + "</span> " +
          '<span class="status">' + esc(i.error || "error") + "</span>";
        ul.appendChild(li);
      });
    } else if (data.sync.state === "stale") {
      state.textContent = "Datos antiguos: se está actualizando en segundo plano.";
    } else if (data.sync.state === "partial" || data.sync.state === "error") {
      state.textContent = "Actualización parcial: alguna fuente no está disponible.";
      state.classList.add("error");
    } else {
      state.textContent = "Mapa disponible";
    }
    if (data.map || data.sync.state === "ok") {
      if (initiatives && initiatives.length) {
        initiatives.forEach(function (init, index) {
          var current = ul.children[index];
          var existing = current && current.dataset.key === init.key ? current : null;
          var row = issueRow(init, 0, null, existing);
          if (!current) ul.appendChild(row);
          else if (!existing) ul.replaceChild(row, current);
          renderSubtree(init, row, 0);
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
    var bits = [name];
    if (src.last_ok_at) {
      bits.push("última consulta: " + src.last_ok_at);
    } else {
      bits.push("aún no verificado");
    }
    if (src.error) {
      bits.push("fallo: " + src.error);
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
    if (src.jira) parts.push(freshnessLabel("Jira", src.jira));
    if (src.github) parts.push(freshnessLabel("GitHub", src.github));
    el.textContent = parts.join("  |  ");
    el.classList.toggle("stale", sync.state === "stale" || sync.state === "partial");
  }

  function load() {
    fetch(prefix + "/api/projects", { headers: { Accept: "application/json" } })
      .then(function (r) { return r.json(); })
      .then(render)
      .catch(function () {
        $("#sync-state").textContent = "No se pudo cargar el proyecto.";
      });
  }

  function wireToggle() {
    $("#initiatives").addEventListener("click", function (ev) {
      var btn = ev.target.closest("[data-toggle]");
      if (!btn) return;
      var key = btn.getAttribute("data-toggle");
      var li = btn.closest("li.node");
      var ul = li ? li.querySelector(":scope > ul.subtree") : null;
      if (!ul) return;
      var open = ul.hidden;
      ul.hidden = !open;
      btn.textContent = open ? "▾" : "▸";
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      openState[key] = open;
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    $("#new-project").addEventListener("click", showForm);
    $("#empty-new").addEventListener("click", showForm);
    var doRetry = function () {
      fetch(prefix + "/api/retry", { method: "POST" })
        .then(function (r) { return r.json(); })
        .then(render)
        .catch(function () { $("#sync-state").textContent = "El reintento falló."; });
    };
    $("#retry-sync").addEventListener("click", doRetry);
    var manual = $("#manual-refresh");
    if (manual) manual.addEventListener("click", doRetry);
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
          showForm();
          show($("#project-form"), false);
          render(res.body);
        })
        .catch(function () { renderErrors([{ field: "name", message: "Error de red" }]); });
    });
    document.getElementById("add-ref-form").addEventListener("submit", function (ev) {
      ev.preventDefault();
      var form = ev.target;
      var payload = new URLSearchParams();
      payload.set("reference", form.elements["reference"].value);
      payload.set("kind", form.elements["kind"].value);
      clearErrors();
      fetch(prefix + "/api/add-reference", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: payload.toString(),
      })
        .then(function (r) {
          return r.json().then(function (body) { return { ok: r.ok, body: body }; });
        })
        .then(function (res) {
          if (!res.ok) {
            (res.body.errors || []).forEach(function (e) {
              var p = document.querySelector('[data-error-for="' + e.field + '"]');
              if (p) { p.textContent = e.message; p.hidden = false; }
            });
            return;
          }
          form.elements["reference"].value = "";
          render(res.body);
        })
        .catch(function () {
          var p = document.querySelector('[data-error-for="reference"]');
          if (p) { p.textContent = "Error de red"; p.hidden = false; }
        });
    });
    wireToggle();
    load();
    async function poll() {
      try {
        if (document.hidden || $("#project-view").hidden) return;
        var previous = snapshot;
        var response = await fetch(prefix + "/api/projects?cached=1", {cache: "no-store"});
        if (!response.ok) return;
        var data = await response.json();
        if (snapshot === previous && !$("#project-view").hidden &&
            JSON.stringify(data) !== previous) render(data);
      } catch (_) {
        // Keep the last view until the next successful read.
      } finally {
        setTimeout(poll, 5000);
      }
    }
    setTimeout(poll, 5000);
  });
})();
