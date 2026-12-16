(function () {
  "use strict";

  var prefix = window.APP_PREFIX || "";
  var releaseId = new URLSearchParams(location.search).get("release");

  function releaseUrl(path) {
    return prefix + path + "?release=" + encodeURIComponent(releaseId);
  }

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
    show($("#load-status"), false);
    show($("#release-picker"), false);
    show($("#activity"), false);
    show($("#project-form"), true);
    show($("#project-view"), false);
    show($("#empty-state"), false);
    clearErrors();
    $("#f-name").focus();
  }

  function daysLabel(days) {
    if (days === null || days === undefined) return "—";
    if (days < 0) return Math.abs(days) + " days overdue";
    if (days === 0) return "today";
    return days + " days remaining";
  }

  function renderReleases(releases) {
    show($("#release-picker"), releases.length > 0);
    show($("#empty-state"), !releases.length);
    $("#release-list").innerHTML = releases.map(function (row) {
      var h = row.header, g = row.progress, sources = row.sync.sources;
      var jira = sources.jira;
      var pr = sources.github;
      var jiraLabel = jira.error ? "Jira incomplete" : {
        ok: "Jira up to date", stale: "Jira data stale", never: "Jira not checked yet"
      }[jira.state];
      var prLabel = pr.state === "paused" ? "PR updates paused" :
        !pr.configured ? "GitHub not configured" : pr.error ? "PRs incomplete" :
        pr.state === "ok" ? "PRs up to date" : pr.state === "stale" ? "PR data stale" : "PRs not checked yet";
      return '<a class="release-card" href="?release=' + row.id + '">' +
        '<div class="release-title"><h2>' + esc(h.release) + '</h2><span>Open map →</span></div>' +
        '<div class="release-dates"><span>Branch Cut · ' + esc(h.branch_cut) + '</span><b>' +
        esc(daysLabel(h.days_remaining)) + '</b></div>' +
        '<div class="release-progress"><div class="caption">Jira progress</div>' +
        (g ? branchProgress(g) : '<span>Awaiting discovery</span>') + '</div>' +
        '<div class="release-sources"><span>' + row.roots + (row.roots === 1 ? " reference" : " references") +
        '</span><span class="' + (jira.error ? "warn" : "") + '">' + jiraLabel +
        '</span><span>' + prLabel + '</span></div></a>';
    }).join("");
  }

  var TARGET_LABELS = {
    ok: "matching target",
    missing: "missing target",
    mismatch: "release mismatch",
    multi: "multiple targets",
    unknown: "target not verified"
  };

  var DELIVERY_LABELS = {
    delivered: "delivered",
    pending_jira: "waiting for Jira",
    pending_pr: "waiting for PRs",
    branch_incompatible: "incompatible branch",
    backport_pending: "waiting for backport",
    without_pr: "complete (no PR required)",
    unverifiable: "unverified"
  };

  var FILTER_LABELS = {
    missing_targets: "Missing targets",
    blocked: "Blocked",
    unmerged_prs: "Unmerged PRs"
  };

  var IND_STATE_LABELS = {
    ok: "available",
    no_tasks: "No eligible tasks"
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
    g.textContent = "Global (leaf tasks): " +
      (prog.global.state === "no_tasks"
        ? "No eligible tasks"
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
    own.textContent = "Own status — Epics: " +
      (prog.own_state.epics.state === "no_tasks" ? "No epics"
        : prog.own_state.epics.completed + "/" + prog.own_state.epics.total) +
      " · Initiatives: " +
      (prog.own_state.initiatives.state === "no_tasks" ? "No initiatives"
        : prog.own_state.initiatives.completed + "/" + prog.own_state.initiatives.total);
    // Review: unknown types/statuses flagged, never silent.
    var rev = $("#progress-review");
    if (prog.review && prog.review.length) {
      rev.hidden = false;
      rev.querySelector("summary").textContent = "Needs review (" + prog.review.length + ")";
      var missing = new Set((data.map?.initiatives || []).filter(i => i.error).map(i => i.key));
      rev.querySelector("ul").innerHTML = prog.review.map(function (r) {
        var reason = missing.has(r.key) ? "Could not read from Jira" :
          r.reason === "unknown_type" ? "Unknown issue type" : "Unknown status";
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
      summary.textContent = FILTER_LABELS[name] + (noGitHub ? " · Not verified" : " (" + rows.length + ")");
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
              (r.pr.state === "draft" ? "draft"
               : r.pr.state === "open" ? "open"
               : r.pr.state === "closed" ? "closed without merging"
               : r.pr.state) + ")";
          }
          li.innerHTML =
            '<a class="key" href="' + esc((r.pr && r.pr.url) ||
              issueUrls.get(r.key) || "https://redhat.atlassian.net/browse/" + r.key) +
              '" target="_blank" rel="noopener">' +
              esc(label || r.key) + "</a>" +
            '<span class="attention-reason">' + esc(r.reason || "") + "</span>" +
            (ctx ? '<a class="attention-context" href="#' + esc(r.context[0]) + '">' + esc(ctx) + "</a>" : "");
          ul.appendChild(li);
        });
        detail.appendChild(ul);
      } else {
        var message = document.createElement("p");
        message.textContent = noGitHub ? "GitHub has not been verified yet." : "No matches in the current map.";
        detail.appendChild(message);
      }
      container.appendChild(detail);
    });
  }

  function targetsLabel(t) {
    if (!t) return "";
    var label = TARGET_LABELS[t.state] || t.state;
    if (t.state === "multi") {
      label += t.includes_project ? " (includes this release)"
                                  : " (does not include this release)";
    }
    if (t.values && t.values.length) label += ": " + t.values.join(", ");
    return label;
  }

  function branchProgress(ind) {
    if (!ind?.total) return '<span class="no-tasks">No eligible tasks</span>';
    return '<span class="ratio">' + percentLabel(ind.percent) + " · " +
      ind.completed + "/" + ind.total + '</span><progress aria-label="Jira progress" max="' +
      ind.total + '" value="' + ind.completed + '"></progress>';
  }

  function issueRow(node, path, kind, existing) {
    var li = existing || document.createElement("li");
    li.className = "node" + (node.manual ? " manual" : "");
    li.dataset.key = node.key;
    var kids = (node.children || []).concat(node.related || []);
    var prs = node.prs || [];
    var root = path === node.key;
    var open = openState.get(path) ?? !!selected;
    var url = issueUrls.get(node.key);
    var html = '<div class="issue-row">';
    if (kids.length || prs.length) {
      html += '<button type="button" class="toggle" data-toggle="' + esc(node.key) +
        '" data-path="' + esc(path) + '" aria-expanded="' + open +
        '" aria-label="Toggle details for ' + esc(node.key) + '">▸</button>';
    }
    html += '<div class="issue-body"><div class="identity"><a class="key" href="' + esc(url) +
      '" target="_blank" rel="noopener">' + esc(node.key) + "</a>";
    if (node.type) html += '<span class="type">' + esc(node.type) + "</span>";
    if (kind) html += '<span class="kind">' + esc(kind) + (node.in_scope ? "" : " · out of scope") + "</span>";
    html += "</div>";
    var title = esc(node.title || (node.error ? "Issue unavailable" : "Untitled"));
    if (node.error && node.children.length && !selected) {
      title = esc(node.children.map(child => child.key).join(" · "));
    }
    html += root && !selected ? '<a class="title" href="#' + esc(node.key) + '">' + title + " ↗</a>" :
      '<span class="title">' + title + "</span>";
    html += '<div class="issue-meta">';
    if (node.status) html += '<span class="status' + (node.completed ? " done" : "") + '">' + esc(node.status) + "</span>";
    if (node.assignee) html += '<span>' + esc(node.assignee) + "</span>";
    if (root && node.children.length) html += '<span>' + node.children.length +
      (node.children.length === 1 ? " child" : " children") + "</span>";
    if (!root && node.children.length) html += branchProgress(node.progress);
    var prCount = node.pr_total ?? prs.length;
    if (prCount) html += '<span>' + prCount + (prCount === 1 ? " PR" : " PRs") + "</span>";
    else if (!kind && !node.error && !project.release.pr_paused && project.sync.sources?.github?.configured !== false &&
             (selected || node.pr_state === "absent")) {
      html += '<span>' + ({absent: "No PRs found", unverified: "PRs not checked",
        unverifiable: "PRs not verified"})[node.pr_state] + "</span>";
    }
    var tl = targetsLabel(node.targets);
    if (tl && !node.error && (node.type === "Epic" || node.targets.values.length || (selected && root)))
      html += '<span class="targets" data-target="' + esc(node.targets.state) + '">' + esc(tl) + "</span>";
    if (node.manual) html += '<span class="manual-tag">manual</span>';
    if (!node.error && !kind && !["Epic", "Feature"].includes(node.type) && project.delivery?.[node.key]) {
      var dv = project.delivery[node.key];
      html += '<span class="delivery delivery-' + esc(dv.state) +
        '" data-delivery="' + esc(dv.state) + '" title="' +
        esc(dv.reasons && dv.reasons.length
            ? dv.reasons.map(function (r) { return r.reason; }).join("; ")
            : "") + '">' +
        "Delivery: " + esc(DELIVERY_LABELS[dv.state] || dv.state) + "</span>";
    }
    (node.blockers || []).forEach(function (b) {
      html += '<span class="blocker">blocked by <a href="' + esc(b.url || "") +
        '" target="_blank" rel="noopener">' + esc(b.key) + "</a> (" +
        esc(b.status || "unknown status") + ", " + esc(b.reason) + ")</span>";
    });
    if (node.error) html += '<span class="error-text">' +
      (/404/.test(node.error) ? "Check Jira access or issue key" : "Could not verify in Jira") + '</span>';
    html += "</div></div>";
    if (root) html += '<div class="branch-progress"><span class="caption">Jira progress</span>' +
      branchProgress(node.progress) + "</div>";
    li.innerHTML = html + "</div>";
    if (kids.length || prs.length) {
      var ul = document.createElement("ul");
      ul.className = "subtree";
      ul.hidden = !open;
      prs.forEach(function (pr) { ul.appendChild(prRow(pr)); });
      kids.forEach(function (child) {
        var label = {doc: "related documentation", relates: "related", split: "split", other: "related"};
        ul.appendChild(issueRow(child, path + "/" + (child.kind || "child") + ":" + child.key, label[child.kind]));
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
    var stateLabels = { draft: "draft", open: "open",
                        merged: "merged", closed: "closed without merging" };
    var html = '<div class="pr-info">';
    html += '<span class="pr-badge">PR</span>';
    if (project.release.pr_paused) html += '<span class="status">Cached</span>';
    html += '<a class="key" href="' + esc(pr.url || "") + '" target="_blank" rel="noopener">' +
      esc(pr.repo) + "#" + esc(pr.number) + "</a>";
    html += '<span class="title">' + esc(pr.title || "") + "</span>";
    html += '<span class="pr-state">' + esc(stateLabels[pr.state] || pr.state) + "</span>";
    if (pr.base_ref) html += '<span class="pr-branch">→ ' + esc(pr.base_ref) + "</span>";
    if (pr.keys?.length > 1) html += '<span class="shared">Shared: ' + esc(pr.keys.join(", ")) + "</span>";
    (pr.provenance || []).forEach(function (p) {
      html += '<span class="provenance">' +
        (p === "dev_link" ? "explicit link" : "text match") +
        "</span>";
    });
    // Review signal (only when available).
    if (pr.review && pr.review.decision) {
      html += '<span class="pr-review">review: ' + esc(pr.review.decision) + "</span>";
    }
    // CI signal (only when available).
    if (pr.checks && pr.checks.statuses) {
      var st = pr.checks.statuses;
      if (st.failure) html += '<span class="pr-ci fail">CI failed (' + st.failure + ")</span>";
      else if (st.pending) html += '<span class="pr-ci">CI pending</span>';
      else if (st.success && st.success === pr.checks.total) html += '<span class="pr-ci ok">CI passed</span>';
      else html += '<span class="pr-ci">CI inconclusive</span>';
    } else html += '<span class="pr-ci">CI not verified</span>';
    (pr.blockers || []).forEach(function (b) {
      if (b.kind !== "ci") html += '<span class="blocker">' + esc(b.reason) + "</span>";
    });
    html += '</div><dl class="participants">';
    function people(label, names) {
      if (names?.length) html += "<dt>" + label + "</dt><dd>" + esc(names.map(n => "@" + n).join(", ")) + "</dd>";
    }
    people("Author", pr.author && [pr.author]);
    people("Assignees", pr.assignees);
    people("Review requested", pr.requested_reviewers);
    people("Reviews", Object.entries(pr.review?.latest || {}).map(([user, state]) => user + " (" + state + ")"));
    li.innerHTML = html + "</dl>";
    return li;
  }

  // The same issue can occur on different branches.
  var openState = new Map();
  var issueUrls = new Map();
  var project, selected = "";

  function renderSections() {
    var roots = project.map?.initiatives || [];
    var next = roots.find(r => r.key === location.hash.slice(1))?.key || "";
    if (selected !== next) openState.clear();
    selected = next;
    show($("#overview"), !selected);
    show($("#branch-actions"), !!selected);
    $("#initiatives").classList.toggle("detail", !!selected);
    var entries = [{key: "map", title: "Map", progress: project.progress?.global}, ...roots];
    var picker = $("#section-picker");
    picker.textContent = "";
    $("#section-links").innerHTML = entries.map(function (entry) {
      var active = entry.key === (selected || "map");
      var label = entry.key === "map" ? entry.title : entry.key + (entry.title ? " · " + entry.title : "");
      var percent = percentLabel(entry.progress?.percent);
      picker.add(new Option(label + " · " + percent, entry.key, false, active));
      return '<a href="#' + esc(entry.key) + '" title="' + esc(label) + '"' +
        (active ? ' aria-current="page"' : "") + '><span>' +
        (entry.title && entry.key !== "map" ? '<small>' + esc(entry.key) + "</small>" : "") +
        esc(entry.title || entry.key) + "</span><b>" + percent + "</b></a>";
    }).join("");
    Array.from($("#initiatives").children).forEach(function (row, index) {
      var root = roots[index];
      if (!root) return;
      show(row, !selected || selected === root.key);
      if (!row.hidden) issueRow(root, root.key, null, row);
    });
  }

  var snapshot;
  function render(data) {
    snapshot = JSON.stringify(data);
    project = data;
    show($("#project-form"), false);
    show($("#empty-state"), false);
    if (!data.release) {
      show($("#project-view"), false);
      show($("#empty-state"), true);
      return;
    }
    show($("#project-view"), true);
    show($("#all-releases"), true);
    document.title = data.release.name + " · Feature Atlas";
    var h = data.header;
    $("#release-name").textContent = h.release;
    $("#m-branch-cut").textContent = h.branch_cut || "—";
    var nm = h.next_milestone;
    $("#m-next").textContent = nm ? nm.label + " (" + nm.date + ")" : "No upcoming milestones";
    $("#m-days").textContent = daysLabel(h.days_remaining);
    $("#m-source").textContent = h.source;

    var ms = h.milestones.map(function (m) {
      var overdue = m.date < new Date().toISOString().slice(0, 10);
      return '<span class="' + (overdue ? "overdue" : "") + '">' +
        m.label + " " + m.date + (overdue ? " (overdue)" : "") + "</span>";
    });
    $("#milestone-list").innerHTML = ms.join("");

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
      counts.textContent = "Scope: " + data.counts.scope_total +
        " · Related (out of scope): " + data.counts.related_total;
    } else {
      counts.textContent = "";
    }

    renderProgress(data);
    issueUrls.clear();
    (initiatives || []).forEach(function index(node) {
      issueUrls.set(node.key, node.url || "https://redhat.atlassian.net/browse/" + node.key);
      node.children.forEach(index);
      node.related.forEach(index);
    });
    renderAttention(data);

    if (data.sync.state === "syncing") {
      state.textContent = "Waiting for verification";
    } else if (data.sync.state === "error" && !data.map) {
      state.textContent = "Could not verify the initiatives. " +
        (data.sync.last_error || "Please try again.");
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
      state.textContent = "Showing the last available map.";
    } else if (data.sync.state === "partial" || data.sync.state === "error") {
      state.textContent = "Partial refresh · Showing the latest available data.";
      state.classList.add("error");
    } else {
      state.textContent = "Map ready";
    }
    if (data.map || data.sync.state === "ok") {
      if (initiatives && initiatives.length) {
        initiatives.forEach(function (init, index) {
          if (!ul.children[index]) ul.appendChild(document.createElement("li"));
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
    renderSections();
  }

  function freshnessLabel(name, src) {
    if (!src) return "";
    if (src.state === "paused") return "GitHub · PR updates paused" +
      (src.last_ok_at ? " · Cached as of " + new Date(src.last_ok_at).toLocaleString("en-GB") : "");
    if (src.configured === false) return name + " · Not configured";
    var bits = [name];
    if (src.last_ok_at) {
      bits.push("last successful check: " + new Date(src.last_ok_at).toLocaleString("en-GB",
        {dateStyle: "short", timeStyle: "short"}));
    } else if (!src.error) {
      bits.push("not checked yet");
    }
    if (src.error) {
      bits.push(src.error.replace(/^Jira returned /, "HTTP ").replace(/^Jira rejected/, "Rejected"));
    } else if (src.state === "stale") {
      bits.push("stale");
    } else if (src.state === "ok") {
      bits.push("up to date");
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
      var status = src[id].state === "paused" ? "paused" :
        src[id].configured === false ? "disabled" : src[id].error ? "error" : src[id].state;
      parts.push('<span data-state="' + esc(status) + '">' + esc(freshnessLabel(name, src[id])) + "</span>");
    });
    el.innerHTML = parts.join("");
  }

  var pending = false;
  var running = false;
  var timer, generation = 0;
  var stepLabels = {running: "Running", pending: "Pending", done: "Done",
    partial: "Incomplete", failed: "Error", disabled: "Not configured", blocked: "No data",
    skipped: "Not due", paused: "Paused"};

  function stepLabel(id, step) {
    if (step.state === "skipped" || step.state === "paused") return id === "jira" ? "Jira issues" : "GitHub PRs";
    if (id === "jira") {
      if (step.detail === "account") return "Checking Jira access";
      if (step.key) return "Reading Jira · " + step.key;
      return step.count == null ? "Read Jira" : "Jira · " + step.count + " issues read";
    }
    if (id === "github") {
      if (step.current) return (step.detail === "reviews" ? "Checking PRs" : "Finding PRs") +
        " on GitHub · " + step.current + " of " + step.total;
      return step.count == null ? "Check GitHub" : "GitHub · " + step.count + " PRs found";
    }
    return step.state === "running" ? "Building the work map" : "Work map";
  }

  function setBusy(busy) {
    $("#manual-refresh").disabled = $("#retry-sync").disabled = busy;
    $("#manual-refresh").textContent = busy ? "Refreshing…" : "Refresh";
    $("#retry-sync").textContent = busy ? "Retrying…" : "Retry";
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
    var label = current ? "Refreshing · " + ({jira: "Jira", github: "GitHub", map: "Map"})[current] :
      failed ? "Refresh interrupted" : "Last refresh";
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
        if (document.hidden || !releaseId || (pending && !$("#project-form").hidden) ||
            (!pending && $("#project-view").hidden)) return;
        var response = await fetch(releaseUrl("/api/activity"), {cache: "no-store"});
        if (!response.ok) throw new Error();
        var steps = await response.json();
        if (ticket !== generation || (!pending && $("#project-view").hidden)) return;
        renderActivity(steps);
        if (pending || running) return;
        response = await fetch(releaseUrl("/api/projects") + "&cached=1", {cache: "no-store"});
        if (!response.ok) return;
        var data = await response.json();
        if (ticket === generation && !$("#project-view").hidden &&
            JSON.stringify(data) !== snapshot) render(data);
      } catch (_) {
        if (ticket === generation && (pending || running)) {
          $("#activity-label").textContent = "Connection lost · Retrying…";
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
    $("#activity-label").textContent = "Starting refresh…";
    $("#activity-steps").textContent = "";
    show(panel, true);
    schedule(250);
    try {
      var response = await fetch(form === $("#release-form") ? prefix + path + "?background=1" : releaseUrl(path), {
        method: "POST", body: form ? new URLSearchParams(new FormData(form)) : null
      });
      var data = await response.json();
      if (!response.ok) {
        if (!data.errors) throw new Error();
        renderErrors(data.errors);
        return;
      }
      if (form === $("#add-ref-form")) form.elements.reference.value = "";
      if (form === $("#release-form")) {
        openState.clear();
        releaseId = String(data.release.id);
        history.replaceState(null, "", "?release=" + releaseId);
        form.reset();
      }
      render(data);
    } catch (_) {
      if (form) renderErrors([{field: form.id === "release-form" ? "name" : "reference",
        message: "Could not confirm the refresh."}]);
      else $("#sync-state").textContent = "Could not confirm the refresh.";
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
      openState.set(path, open);
    });
    $("#section-picker").addEventListener("change", ev => { location.hash = ev.target.value; });
    window.addEventListener("hashchange", function () {
      if (!project?.release) return;
      renderSections();
      window.scrollTo(0, 0);
    });
    $("#branch-actions").addEventListener("click", function (ev) {
      if (!ev.target.matches("button")) return;
      var open = ev.target.id === "expand-all";
      document.querySelectorAll("#initiatives > li:not([hidden]) [data-toggle]").forEach(function (button) {
        if (button.getAttribute("aria-expanded") !== String(open)) button.click();
      });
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
    // Older shared links only contained an initiative fragment.
    var legacyLink = releaseId === null && /^#(?:map|[A-Z][A-Z0-9]+-\d+)$/.test(location.hash);
    var listing = releaseId === null && !legacyLink;
    var url = listing ? prefix + "/api/releases" :
      legacyLink ? prefix + "/api/projects" : releaseUrl("/api/projects");
    fetch(url, {cache: "no-store"})
      .then(function (r) {
        if (!r.ok) throw new Error();
        return r.json();
      })
      .then(function (data) {
        if (!$("#project-form").hidden) return;
        show($("#load-status"), false);
        if (listing) return renderReleases(data.releases);
        if (legacyLink && data.release) {
          releaseId = String(data.release.id);
          history.replaceState(null, "", "?release=" + releaseId + location.hash);
        }
        render(data);
        schedule(0);
      })
      .catch(function () {
        $("#load-status").textContent = listing ? "Could not load releases." : "Could not open this release.";
        show($("#all-releases"), !listing);
      });
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) schedule(0);
    });
  });
})();
