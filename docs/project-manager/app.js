(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const setText = (id, value) => { const el = byId(id); if (el) el.textContent = String(value); };
  const make = (tag, className, text) => {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  };
  const safeGitHubUrl = (value) => {
    try {
      const url = new URL(value);
      return url.protocol === "https:" && url.hostname === "github.com" ? url.href : null;
    } catch (_) { return null; }
  };
  const addLink = (parent, href, label) => {
    const safe = safeGitHubUrl(href);
    if (!safe) { parent.appendChild(document.createTextNode(label)); return; }
    const a = make("a", "", label);
    a.href = safe;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    parent.appendChild(a);
  };
  const formatDate = (value) => {
    if (!value) return "Okänd tid";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "Okänd tid" : new Intl.DateTimeFormat("sv-SE", {
      dateStyle: "medium", timeStyle: "short", timeZone: "Europe/Stockholm"
    }).format(date);
  };
  const renderItem = (container, title, meta, badge, badgeClass, href) => {
    const item = make("div", "item");
    const strong = make("strong");
    if (href) addLink(strong, href, title); else strong.textContent = title;
    item.appendChild(strong);
    item.appendChild(make("div", "meta", meta));
    if (badge) item.appendChild(make("span", "pill " + (badgeClass || ""), badge));
    container.appendChild(item);
  };
  const empty = (id, message) => {
    const el = byId(id);
    el.replaceChildren(make("div", "empty", message));
  };
  const showError = (message) => {
    const notice = byId("data-notice");
    notice.className = "notice bad";
    notice.textContent = message;
    ["work-list", "priority-milestone-overview", "priority-backlog-list", "runs-list", "scheduled-runs-list", "recovered-runs-list", "failed-runs-list", "projects-list", "source-list", "source-evidence-list"].forEach((id) => empty(id, "Ingen verifierad live-data tillgänglig."));
  };
  // Keep the snapshot contract unchanged, including old (long) task fields.
  const backlogExcerpt = (value, limit) => {
    const text = String(value || "ej angiven");
    return text.length > limit ? text.slice(0, limit).trimEnd() + " … (fortsättning i detaljer)" : text;
  };
  const milestoneLabels = {verified: "Verifierat", partial: "Delvis verifierat", in_progress: "Pågående", planned: "Planerat", blocked: "Blockerat", unknown: "Okänt"};
  const validMilestoneEvidence = (value) => typeof value === "string" &&
    /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/(?:actions\/runs\/\d+|pull\/\d+|issues\/\d+|blob\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_./-]+)(?:#[A-Za-z0-9_-]+)?$/.test(value);
  const validatedMilestones = (task) => {
    const rows = task.milestones;
    const valid = Array.isArray(rows) && rows.length > 0 && rows.every(m => m &&
      typeof m.id === "string" && /^PM-\d{3}-[A-Z]$/.test(m.id) && m.id.startsWith(task.id + "-") &&
      typeof m.title === "string" && m.title.trim() && typeof m.note === "string" && m.note.trim() &&
      typeof m.acceptance === "string" && m.acceptance.trim() &&
      Object.hasOwn(milestoneLabels, m.status) &&
      Array.isArray(m.dependencies) && m.dependencies.every(d => typeof d === "string" && /^(?:PM-\d{3}(?:-[A-Z])?|F\d{2})$/.test(d)) &&
      new Set(m.dependencies).size === m.dependencies.length &&
      Array.isArray(m.evidence_urls) && m.evidence_urls.every(validMilestoneEvidence) &&
      new Set(m.evidence_urls).size === m.evidence_urls.length);
    const byId = new Map(valid ? rows.map(m => [m.id, m]) : []);
    const acyclic = (m, seen = new Set()) => {
      if (seen.has(m.id)) return false;
      const next = new Set([...seen, m.id]);
      return m.dependencies.every(dep => byId.has(dep) ? acyclic(byId.get(dep), next) : !dep.startsWith(task.id + "-"));
    };
    if (!valid || byId.size !== rows.length || !rows.every(m => acyclic(m)) ||
        rows.some(m => m.status === "verified" && (!m.evidence_urls.length ||
          m.dependencies.some(dep => byId.get(dep)?.status !== "verified")))) {
      return null;
    }
    return rows;
  };
  const renderMilestones = (item, task) => {
    if (task.milestones === undefined) {
      item.appendChild(make("div", "meta", "Delmål: ej strukturerade i denna snapshot."));
      return;
    }
    const rows = validatedMilestones(task);
    if (!rows) {
      item.appendChild(make("div", "meta backlog-warning", "Delmålsdata ogiltig eller ofullständig – ingen framstegsberäkning."));
      return;
    }
    const complete = rows.filter(m => m.status === "verified").length;
    const wrapper = make("details", "backlog-details milestone-list");
    const unassessed = rows.filter(m => m.status === "unknown").length;
    if (unassessed === rows.length) {
      wrapper.appendChild(make("summary", "", "Delmål · " + rows.length + " ej individuellt bedömda"));
      wrapper.appendChild(make("div", "meta", "Planeringsdelmål; ingen framstegsberäkning innan individuell statusbedömning."));
    } else {
      wrapper.appendChild(make("summary", "", "Delmål · " + complete + " av " + rows.length + " helt verifierade enligt backloggen" +
        (unassessed ? " · " + unassessed + " okända" : "")));
      const progress = make("progress", "milestone-progress");
      progress.max = rows.length;
      progress.value = complete;
      progress.setAttribute("aria-label", complete + " av " + rows.length + " dokumenterat verifierade delmål");
      wrapper.appendChild(progress);
      wrapper.appendChild(make("div", "meta", "Räknar endast helt verifierade delmål med evidens och uppfyllda interna beroenden. Inte procent av hela projektet."));
    }
    for (const m of rows) {
      const row = make("details", "backlog-details milestone-row");
      row.appendChild(make("summary", "", m.id + " · " + m.title + " · " + milestoneLabels[m.status]));
      row.appendChild(make("div", "meta", "Läge: " + m.note));
      row.appendChild(make("div", "meta", "Klart när: " + m.acceptance));
      row.appendChild(make("div", "meta", "Beroenden: " + (m.dependencies.join(", ") || "Inga angivna")));
      const evidence = make("div", "meta");
      evidence.appendChild(document.createTextNode("Evidens: "));
      if (!m.evidence_urls.length) evidence.appendChild(document.createTextNode("ej angiven"));
      m.evidence_urls.forEach((url, i) => { if (i) evidence.appendChild(document.createTextNode(" · ")); addLink(evidence, url, "Referens " + (i + 1)); });
      row.appendChild(evidence);
      wrapper.appendChild(row);
    }
    item.appendChild(wrapper);
  };
  const renderMilestoneOverview = (overview, groups) => {
    const tasks = [...groups.values()].flat();
    const structured = tasks.filter(t => t.milestones !== undefined);
    const parsed = structured.map(t => [t, validatedMilestones(t)]);
    const all = parsed.flatMap(([, rows]) => rows || []);
    if (!structured.length) {
      overview.appendChild(make("div", "meta", "Delmålsöversikt ej tillgänglig i denna snapshot."));
      return;
    }
    if (parsed.some(([, rows]) => !rows) ||
        new Set(all.map(m => m.id)).size !== all.length ||
        structured.some(t => tasks.filter(other => other.id === t.id).length !== 1)) {
      overview.appendChild(make("div", "meta backlog-warning", "Delmålsöversikt: ogiltiga eller tvetydiga ID:n – ingen samlad framstegsberäkning."));
      return;
    }
    const byTask = new Map(parsed);
    const counts = (rows) => {
      const n = Object.fromEntries(Object.keys(milestoneLabels).map(status => [status, rows.filter(m => m.status === status).length]));
      return n.unknown === rows.length
        ? rows.length + " ej individuellt bedömda"
        : n.verified + " av " + rows.length + " helt verifierade · " + n.in_progress + " pågår · " +
          n.partial + " delvis · " + n.blocked + " blockerade · " + n.unknown + " okända" +
          (n.planned === undefined ? "" : " · " + n.planned + " planerade");
    };
    overview.appendChild(make("h3", "", "Samlad delmålsöversikt"));
    overview.appendChild(make("div", "meta", structured.length + " av " + tasks.length + " uppgifter har strukturerade delmål · " + counts(all) + ". Inte procent av hela projektet."));
    for (const [group, members] of groups) {
      if (!members.length) continue;
      const covered = members.filter(t => byTask.has(t));
      const rows = covered.flatMap(t => byTask.get(t));
      overview.appendChild(make("div", "meta", group + " · " + covered.length + "/" + members.length + " uppgifter med delmål · " +
        (rows.length ? counts(rows) : "delmål ej strukturerade")));
    }
  };
  const renderPriorityBacklog = (backlog) => {
    const backlogSummary = byId("priority-backlog-summary");
    const backlogEl = byId("priority-backlog-list");
    backlogEl.replaceChildren();
    const overview = byId("priority-milestone-overview");
    overview.replaceChildren();
    if (!backlog || backlog.status !== "success" || !Array.isArray(backlog.tasks)) {
      backlogSummary.textContent = "Den prioriterade backloggen kunde inte hämtas komplett. Uppgifter visas inte som om listan vore tom.";
      empty("priority-backlog-list", "Ingen verifierad prioriterad backlogg tillgänglig.");
      return;
    }
    backlogSummary.textContent = backlog.task_count + " strukturerade uppgifter · källa " +
      backlog.source_repository + "/" + backlog.source_path +
      (backlog.source_commit ? " · commit " + backlog.source_commit.slice(0, 7) : "");
    const groups = new Map([["P0", []], ["P1", []], ["P2", []], ["P3", []], ["Övrig / okänd prioritet", []]]);
    backlog.tasks.forEach((task) => {
      const match = String(task.priority || "").match(/^P[0-3](?=\s|$)/i);
      groups.get(match ? match[0].toUpperCase() : "Övrig / okänd prioritet").push(task);
    });
    renderMilestoneOverview(overview, groups);
    const labels = {"P0": "P0 · Högsta prioritet", "P1": "P1 · Prioriterad utveckling", "P2": "P2 · Senare utveckling", "P3": "P3 · Långsiktig utveckling"};
    for (const [group, tasks] of groups) {
      if (!tasks.length) continue;
      const section = make("section", "backlog-group");
      section.appendChild(make("h3", "", (labels[group] || group) + " (" + tasks.length + ")"));
      for (const task of tasks) {
        const item = make("article", "item backlog-item");
        const title = make("strong");
        addLink(title, task.source_url, task.id + " · " + task.title);
        item.appendChild(title);
        item.appendChild(make("span", "pill " + (group === "P0" || group === "P1" ? "next" : ""), task.priority || "Prioritet ej angiven"));
        if (task.duplicate_id) item.appendChild(make("div", "meta backlog-warning", "VARNING: ID förekommer på flera uppgifter"));
        item.appendChild(make("div", "meta", "Status: " + backlogExcerpt(task.status, 260)));
        item.appendChild(make("div", "meta", "Nästa steg: " + backlogExcerpt(task.next_step, 240)));
        renderMilestones(item, task);
        const details = make("details", "backlog-details");
        details.appendChild(make("summary", "", "Mål, full status och nästa steg"));
        for (const [label, value] of [["Mål", task.goal], ["Status", task.status], ["Nästa steg", task.next_step], ["Evidens", task.evidence]]) {
          details.appendChild(make("div", "meta", label + ": " + (value || "ej angiven")));
        }
        const source = make("div", "meta");
        addLink(source, task.source_url, "Öppna hela backloggen i GitHub");
        details.appendChild(source);
        item.appendChild(details);
        section.appendChild(item);
      }
      backlogEl.appendChild(section);
    }
    if (backlog.duplicate_ids?.length) {
      backlogEl.appendChild(make("div", "meta backlog-warning", "Dubblett-ID i källbackloggen: " + backlog.duplicate_ids.join(", ") +
        ". Uppgifterna visas separat och har inte slagits ihop."));
      if (Array.isArray(backlog.id_collisions)) for (const collision of backlog.id_collisions) {
        if (typeof collision.id === "string" && Number.isInteger(collision.headings) && Number.isInteger(collision.structured_tasks))
          backlogEl.appendChild(make("div", "meta", collision.id + ": " + collision.headings + " rubriker, " + collision.structured_tasks + " strukturerade uppgifter."));
      }
    }
  };
  const renderSourceEvidence = (data, partial, stale) => {
    const summary = byId("source-evidence-summary");
    const list = byId("source-evidence-list");
    list.replaceChildren();
    const hold = () => {
      summary.textContent = "Okänd eller partiell snapshot-evidens – ingen verifierad täckningssiffra.";
      empty("source-evidence-list", "Ingen verifierad källrapport tillgänglig.");
    };
    const registry = data?.source_registry;
    const project = Array.isArray(data?.projects) ? data.projects.filter(p => p?.repository === "dahlinrobert-lgtm/Skog") : [];
    const evidence = project.length === 1 ? project[0].source_snapshot_evidence : null;
    const labels = {fresh: "Aktuell vid observation", stale: "Föråldrad vid observation", unknown: "Okänd", not_scheduled: "Ej schemalagd"};
    const object = (o) => o !== null && typeof o === "object" && !Array.isArray(o);
    const id = (r) => typeof r?.source_id === "string" && r.source_id.length > 0;
    if (partial || registry?.status !== "success" || !Array.isArray(registry.sources) ||
        registry.expected_sources !== registry.sources.length || !registry.sources.length ||
        registry.source_repository !== "dahlinrobert-lgtm/Skog" || registry.source_ref !== "main" ||
        evidence?.status !== "success" || evidence.schema_version !== 1 || evidence.tree_truncated !== false ||
        evidence.source_repository !== registry.source_repository || evidence.source_ref !== "main" ||
        evidence.security?.read_only !== true || evidence.security?.source_feature_data_downloaded !== false ||
        evidence.security?.source_repository_writes !== false || !Array.isArray(evidence.sources) ||
        !registry.sources.every(id) || !evidence.sources.every(id)) return hold();
    const registered = new Map(registry.sources.map(r => [r.source_id, r]));
    const rows = new Map(evidence.sources.map(r => [r.source_id, r]));
    if (registered.size !== registry.sources.length || rows.size !== evidence.sources.length ||
        rows.size !== registered.size || [...registered.keys()].some(k => !rows.has(k))) return hold();
    const validRow = (r) => {
      if (typeof r.adapter_configured !== "boolean" || r.cadence !== registered.get(r.source_id)?.cadence ||
          !object(r.freshness) || r.freshness.cadence !== r.cadence || !Object.hasOwn(labels, r.freshness.status) ||
          !object(r.latest_complete_snapshot) || !object(r.latest_attempt) || !object(r.snapshot_inventory) ||
          typeof r.latest_complete_snapshot.status !== "string" || typeof r.latest_attempt.status !== "string") return false;
      if (!r.adapter_configured && (r.latest_complete_snapshot.status !== "unknown" ||
          r.latest_attempt.status !== "unknown" || r.snapshot_inventory.count !== null ||
          !["unknown", "not_scheduled"].includes(r.freshness.status))) return false;
      if (["fresh", "stale"].includes(r.freshness.status) &&
          (["unknown", "partial", "failed"].includes(r.latest_complete_snapshot.status) ||
           typeof r.freshness.observed_at_utc !== "string" ||
           !Number.isFinite(Date.parse(r.freshness.observed_at_utc)) ||
           !Number.isFinite(r.freshness.age_hours) || r.freshness.age_hours < 0 ||
           !Number.isFinite(r.freshness.stale_after_hours) || r.freshness.stale_after_hours <= 0 ||
           (r.freshness.status === "fresh" && r.freshness.age_hours > r.freshness.stale_after_hours))) return false;
      return true;
    };
    if (![...rows.values()].every(validRow)) return hold();
    const adapted = [...rows.values()].filter(r => r.adapter_configured).length;
    const c = evidence.coverage;
    if (!object(c) || c.registered_sources !== rows.size || c.sources_with_adapter_evidence !== adapted ||
        c.sources_without_adapter_evidence !== rows.size - adapted ||
        c.status !== (adapted === rows.size ? "complete" : "adapter_coverage_incomplete")) return hold();
    const counts = {fresh: 0, stale: 0, unknown: 0, not_scheduled: 0};
    for (const r of rows.values()) counts[r.freshness.status]++;
    summary.textContent = (stale ? "VARNING: äldre än 24 timmar – historisk observation. " : "") +
      adapted + "/" + rows.size + " med adapterevidens · " + (rows.size - adapted) + " utan · " +
      "Vid observation: " + counts.fresh + " aktuella, " + counts.stale + " föråldrade, " +
      counts.unknown + " okända, " + counts.not_scheduled + " ej schemalagda. Adapterevidens är inte källfullständighet.";
    const value = (v) => typeof v === "string" && v ? v : "okänt";
    const count = (v) => Number.isSafeInteger(v) && v >= 0 ? String(v) : "okänt";
    for (const [sourceId, source] of registered) {
      const row = rows.get(sourceId), snap = row.latest_complete_snapshot, attempt = row.latest_attempt;
      const item = make("details", "item");
      item.appendChild(make("summary", "", (source.name || sourceId) + " · " + labels[row.freshness.status]));
      item.appendChild(make("div", "meta", sourceId + " · Kadens: " + value(row.cadence) +
        " · Adapter: " + (row.adapter_configured ? "ja" : "nej")));
      item.appendChild(make("div", "meta", "Senaste kompletta snapshot: " + value(snap.status) +
        " · Observation: " + formatDate(snap.observed_at_utc || snap.captured_at_utc) +
        " · Poster: " + count(snap.records)));
      item.appendChild(make("div", "meta", "Senaste försök: " + value(attempt.status) +
        " / " + value(attempt.conclusion) + " · " + formatDate(attempt.created_at)));
      const run = safeGitHubUrl(attempt.url);
      if (run && /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/actions\/runs\/\d+$/.test(run)) addLink(item, run, "Körningsevidens");
      const scope = object(row.scope) ? row.scope.type : row.scope;
      item.appendChild(make("div", "meta", "Omfattning: " + value(scope) +
        " · Inventerade arkiv: " + count(row.snapshot_inventory.count)));
      if (typeof row.freshness.reason === "string") item.appendChild(make("div", "meta", row.freshness.reason));
      if (typeof snap.reason === "string") item.appendChild(make("div", "meta", snap.reason));
      if (Array.isArray(row.limitations)) for (const limit of row.limitations) {
        if (typeof limit === "string") item.appendChild(make("div", "meta", limit));
      }
      if (sourceId === "skogsstyrelsen.harvest_notifications") {
        const archive = row.national_archive?.freshness?.status;
        const pilot = row.pilot_snapshot_freshness?.status;
        item.appendChild(make("div", "meta", "Nationellt arkiv: " + (Object.hasOwn(labels, archive) ? labels[archive] : "Okänd") +
          " · Gräsmyr-pilot: " + (Object.hasOwn(labels, pilot) ? labels[pilot] : "Okänd")));
      }
      list.appendChild(item);
    }
  };

  const render = (data, publication) => {
    if (!data || data.schema_version !== 1 || !Array.isArray(data.projects) ||
        !Number.isFinite(data.expected_repositories) || !Number.isFinite(data.successful_repositories)) {
      throw new Error("JSON-filen har ett okänt eller ofullständigt schema.");
    }
    const observed = new Date(data.observed_at_utc);
    if (Number.isNaN(observed.getTime())) throw new Error("Snapshot saknar giltig observationstid.");
    const ageHours = (Date.now() - observed.getTime()) / 3600000;
    const partial = data.status !== "success" ||
      data.successful_repositories !== data.expected_repositories ||
      data.failed_repositories !== 0 ||
      !data.source_registry || data.source_registry.status !== "success" ||
      !data.priority_backlog || data.priority_backlog.status !== "success";
    const stale = ageHours > 24;
    const notice = byId("data-notice");
    notice.className = "notice " + (partial || stale ? "bad" : "good");
    const statusText = partial
      ? "PARTIELL INSAMLING – visa inte sammanställningen som komplett. "
      : "Insamlingen lyckades för samtliga registrerade projekt. ";
    const registryText = data.registry_status === "seed"
      ? "Projektregistret är fortfarande en manuellt kuraterad seed. "
      : "";
    const freshnessText = stale
      ? "VARNING: snapshoten är äldre än 24 timmar. "
      : "Dataålder under 24 timmar. ";
    const publicationText = publication
      ? " Publicerad från inventeringskörning #" + publication.source_workflow_run_id +
        " · " + formatDate(publication.published_at_utc) + "."
      : "";
    notice.textContent = statusText + registryText + freshnessText +
      "Observerad: " + formatDate(data.observed_at_utc) + "." + publicationText +
      " Senaste 20 workflow-körningarna per repo visas; detta är inte fullständig körhistorik.";
    setText("metric-projects", data.successful_repositories + "/" + data.expected_repositories);
    const projects = data.projects;
    const work = projects.flatMap((p) => (p.open_work_items || []).map((item) => ({...item, project: p})));
    const runs = projects.flatMap((p) => (p.latest_workflow_runs || []).map((run) => ({...run, project: p})));
    const failedRuns = runs.filter((r) => r.status === "completed" && r.conclusion && r.conclusion !== "success");
    const workflowKey = (r) => String(r.workflow_id || r.workflow_path || r.name || "unknown") + "|" + r.project.repository;
    const workflowContext = (r) => [r.scope_label || "Geografisk nivå ej registrerad", r.geography_scope || "unknown", r.rollout_stage || "unknown"].join(" · ");
    const hasLaterSuccess = (run) => runs.some((candidate) =>
      workflowKey(candidate) === workflowKey(run) &&
      candidate.status === "completed" && candidate.conclusion === "success" &&
      String(candidate.created_at || "") > String(run.created_at || ""));
    const scheduledRuns = runs.filter((r) => r.event === "schedule");
    const scheduledActive = scheduledRuns.filter((r) => r.status !== "completed");
    const scheduledFailures = scheduledRuns.filter((r) =>
      r.status === "completed" && r.conclusion && r.conclusion !== "success" && !hasLaterSuccess(r));
    const recoveredFailures = failedRuns.filter(hasLaterSuccess);
    const unresolvedFailures = failedRuns.filter((r) => r.event !== "schedule" && !hasLaterSuccess(r));
    const successfulRuns = runs.filter((r) => r.status === "completed" && r.conclusion === "success");
    setText("metric-work", work.length);
    setText("metric-failed", unresolvedFailures.length);
    setText("metric-success", successfulRuns.length);

    const workEl = byId("work-list");
    workEl.replaceChildren();
    work.sort((a,b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
    if (!work.length) empty("work-list", "Inga öppna PR:er eller ärenden i snapshoten.");
    else work.slice(0, 25).forEach((item) => {
      const kind = item.kind === "pull_request" ? "PR" : "Ärende";
      renderItem(workEl, item.project.project_name + " · " + kind + " #" + item.number + " · " + (item.title || "Utan rubrik"),
        "Uppdaterad " + formatDate(item.updated_at) + (item.assignees?.length ? " · Tilldelad: " + item.assignees.join(", ") : ""),
        item.draft ? "Utkast" : "Öppen", "", item.html_url);
    });
    if (work.length > 25) workEl.appendChild(make("div", "meta", "Visar 25 av " + work.length + " öppna poster."));

    renderPriorityBacklog(data.priority_backlog);

    const runsEl = byId("runs-list");
    runsEl.replaceChildren();
    runs.sort((a,b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
    if (!runs.length) empty("runs-list", "Inga workflow-körningar i snapshoten.");
    else runs.slice(0, 30).forEach((run) => {
      const conclusion = run.status === "completed" ? (run.conclusion || "okänd slutsats") : run.status;
      const failed = run.status === "completed" && run.conclusion !== "success";
      renderItem(runsEl, run.project.project_name + " · " + (run.name || "Workflow"),
        "#" + run.run_number + " · " + (run.head_branch || "okänd branch") + " · " + formatDate(run.created_at),
        conclusion, failed ? "blocked" : (run.conclusion === "success" ? "done" : "next"), run.html_url);
    });

    const failedRunsEl = byId("failed-runs-list");
    failedRunsEl.replaceChildren();
    failedRuns.sort((a,b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
    if (!failedRuns.length) {
      empty("failed-runs-list", "Inga avvikande avslut bland de senaste 20 körningarna per repo.");
    } else {
      unresolvedFailures.forEach((run) => {
        renderItem(failedRunsEl, run.project.project_name + " · " + (run.name || "Workflow"),
          "#" + run.run_number + " · " + (run.head_branch || "okänd branch") + " · " + formatDate(run.created_at),
          run.conclusion || "okänd slutsats", "blocked", run.html_url);
      });
    }

    const scheduledEl = byId("scheduled-runs-list");
    scheduledEl.replaceChildren();
    scheduledActive.sort((a,b) => String(b.run_started_at || b.created_at || "").localeCompare(String(a.run_started_at || a.created_at || "")));
    scheduledFailures.sort((a,b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
    if (!scheduledActive.length && !scheduledFailures.length) {
      empty("scheduled-runs-list", "Inga pågående eller olösta schemalagda körningar i snapshoten.");
    } else {
      scheduledActive.forEach((run) => renderItem(scheduledEl,
        run.project.project_name + " · " + (run.name || "Schemalagt workflow"),
        "Pågår sedan " + formatDate(run.run_started_at || run.created_at) +
        " · " + workflowContext(run) + " · " + (run.display_title || run.workflow_path || "Workflow"),
        run.status, "next", run.html_url));
      scheduledFailures.forEach((run) => renderItem(scheduledEl,
        run.project.project_name + " · " + (run.name || "Schemalagt workflow"),
        "Schemalagd körning · " + workflowContext(run) + " · " + (run.display_title || run.workflow_path || "Workflow") +
        " · " + formatDate(run.created_at),
        run.conclusion, "blocked", run.html_url));
    }

    const recoveredEl = byId("recovered-runs-list");
    recoveredEl.replaceChildren();
    recoveredFailures.sort((a,b) => String(b.created_at || "").localeCompare(String(a.created_at || "")));
    if (!recoveredFailures.length) empty("recovered-runs-list", "Inga tidigare fel med en senare lyckad körning i urvalet.");
    else recoveredFailures.forEach((run) => {
      const recovery = runs.find((candidate) => workflowKey(candidate) === workflowKey(run) &&
        candidate.status === "completed" && candidate.conclusion === "success" &&
        String(candidate.created_at || "") > String(run.created_at || ""));
      renderItem(recoveredEl, run.project.project_name + " · " + (run.name || "Workflow"),
        "Fel " + formatDate(run.created_at) + " · senare lyckad körning " +
        formatDate(recovery?.created_at) + " · " + (run.event || "okänt event"),
        "Återhämtat", "done", run.html_url);
    });


    const sourceRegistry = data.source_registry;
    const sourceSummary = byId("source-registry-summary");
    const sourceList = byId("source-list");
    sourceList.replaceChildren();
    if (!sourceRegistry || sourceRegistry.status !== "success" || !Array.isArray(sourceRegistry.sources)) {
      sourceSummary.textContent = "Källregistret kunde inte hämtas komplett. Källstatus visas som okänd.";
      empty("source-list", "Ingen verifierad källregisterdata tillgänglig.");
    } else {
      const sources = sourceRegistry.sources;
      const withOps = sources.filter((s) => s.operations && typeof s.operations === "object");
      sourceSummary.textContent = sources.length + " registrerade källor · " +
        withOps.length + " med operativ status · " + (sources.length - withOps.length) +
        " utan operativ status · registerkontroll " + (sourceRegistry.registry_checked_on || "okänt datum") +
        ". Källan: " + sourceRegistry.source_repository + "/" + sourceRegistry.source_path;
      sources.slice().sort((a,b) => String(a.name || a.source_id).localeCompare(String(b.name || b.source_id), "sv")).forEach((source) => {
        const op = source.operations || {};
        const state = op.snapshot_status || "Ej operativt bedömd";
        const meta = [
          source.source_id,
          source.provider || "Okänd leverantör",
          "Kadens: " + (source.cadence || "okänd"),
          "Geografi: " + (source.geography || "okänd"),
          "Åtkomst: " + (op.access_status || "ej bedömd"),
          "Historik: " + (op.history_status || "ej bedömd"),
          "Kommersiellt: " + (op.commercial_use_status || "ej bedömt"),
          "Kundvisning: " + (op.customer_display_status || "ej bedömd"),
          "Senast verifierad: " + (op.last_verified || "okänt")
        ].join(" · ");
        renderItem(sourceList, source.name || source.source_id, meta, state,
          op.snapshot_status ? (["recurring","time_series"].includes(state) ? "done" : "next") : "", null);
        if (op.next_action) {
          sourceList.lastElementChild.appendChild(make("div", "meta", "Nästa åtgärd: " + op.next_action));
        }
      });
    }

    renderSourceEvidence(data, partial, stale);

    const projectsEl = byId("projects-list");
    projectsEl.replaceChildren();
    projects.forEach((project) => {
      const runCount = (project.latest_workflow_runs || []).length;
      const projectFailed = (project.latest_workflow_runs || []).filter((r) =>
        r.status === "completed" && r.conclusion && r.conclusion !== "success" &&
        !runs.some((candidate) => candidate.project.repository === project.repository &&
          String(candidate.workflow_id || candidate.workflow_path || candidate.name || "unknown") ===
            String(r.workflow_id || r.workflow_path || r.name || "unknown") &&
          candidate.status === "completed" && candidate.conclusion === "success" &&
          String(candidate.created_at || "") > String(r.created_at || ""))).length;
      const details = (project.open_work_items || []).length + " öppna poster · " +
        runCount + "/20 senaste körningar hämtade · " + projectFailed + " misslyckade bland dessa";
      renderItem(projectsEl, project.project_name || project.repository,
        project.repository + " · " + (project.private ? "Privat källrepo" : "Publikt källrepo") +
        " · senast avläst " + formatDate(project.observed_at_utc), details, projectFailed ? "blocked" : "done", project.html_url);
    });
  };

  const authConfig = window.PROJECT_MANAGER_AUTH;
  const authPanel = byId("auth-panel");
  const dashboard = byId("dashboard-content");
  const loginButton = byId("login-button");
  const logoutButton = byId("logout-button");
  const authMessage = byId("auth-message");
  const accessState = byId("access-state");

  const showAuthError = (message) => {
    authMessage.textContent = message;
    authPanel.hidden = false;
    dashboard.hidden = true;
    loginButton.hidden = false;
    loginButton.textContent = "Försök igen";
  };
  const setSignedIn = (account) => {
    accessState.textContent = account.username || account.name || "Inloggad";
    loginButton.hidden = true;
    loginButton.textContent = "Logga in";
    logoutButton.hidden = false;
  };
  const setSignedOut = () => {
    accessState.textContent = "Inte inloggad";
    loginButton.hidden = false;
    loginButton.textContent = "Logga in";
    logoutButton.hidden = true;
    dashboard.hidden = true;
    authPanel.hidden = false;
    authMessage.textContent = "Logga in med ett konto som har läsbehörighet till projekt-manager-containern.";
  };

  if (!window.msal || !authConfig) {
    showAuthError("Inloggningsbiblioteket eller den publika appkonfigurationen kunde inte laddas.");
    return;
  }

  const msalApp = new window.msal.PublicClientApplication({
    auth: {
      clientId: authConfig.clientId,
      authority: "https://login.microsoftonline.com/" + authConfig.tenantId,
      redirectUri: authConfig.redirectUri,
      navigateToLoginRequestUrl: false
    },
    cache: { cacheLocation: "sessionStorage", storeAuthStateInCookie: false }
  });

  const getStorageToken = async (account) => {
    const request = { scopes: [authConfig.storageScope], account };
    try {
      return await msalApp.acquireTokenSilent(request);
    } catch (error) {
      if (error instanceof window.msal.InteractionRequiredAuthError) {
        return await msalApp.acquireTokenPopup(request);
      }
      throw error;
    }
  };

  const loadPrivateSnapshot = async (account) => {
    setSignedIn(account);
    authMessage.textContent = "Hämtar behörighet för Azure Storage …";
    try {
      const tokenResult = await getStorageToken(account);
      const headers = {
        "Authorization": "Bearer " + tokenResult.accessToken,
        "x-ms-date": new Date().toUTCString(),
        "x-ms-version": authConfig.storageApiVersion
      };
      const pointerResponse = await fetch(authConfig.latestUrl, {
        method: "GET",
        cache: "no-store",
        headers
      });
      if (!pointerResponse.ok) {
        throw new Error("Azure latest.json svarade HTTP " + pointerResponse.status +
          ". Kontrollera Storage Blob Data Reader och CORS.");
      }
      const publication = await pointerResponse.json();
      const runId = String(publication.source_workflow_run_id ?? "");
      const expectedPayload = "snapshots/" + runId + "/dashboard-data.json";
      const expectedManifest = "snapshots/" + runId + "/manifest.json";
      if (publication.latest_schema_version !== 1 ||
          publication.snapshot_type !== "read_only_github_inventory" ||
          !/^\d+$/.test(runId) ||
          publication.payload_blob !== expectedPayload ||
          publication.manifest_blob !== expectedManifest ||
          !Number.isSafeInteger(publication.payload_bytes) || publication.payload_bytes <= 0 ||
          !/^[a-f0-9]{64}$/.test(publication.payload_sha256 || "")) {
        throw new Error("latest.json har fel schema eller en ogiltig snapshotreferens.");
      }

      const containerUrl = authConfig.containerUrl.replace(/\/+$/, "");
      const payloadUrl = new URL(expectedPayload, containerUrl + "/");
      if (payloadUrl.origin !== new URL(containerUrl).origin ||
          !payloadUrl.href.startsWith(containerUrl + "/snapshots/")) {
        throw new Error("Snapshotreferensen ligger utanför den konfigurerade Azure-containern.");
      }
      const response = await fetch(payloadUrl.href, {
        method: "GET",
        cache: "no-store",
        headers
      });
      if (!response.ok) {
        throw new Error("Azure snapshot svarade HTTP " + response.status +
          ". Kontrollera behörighet, CORS och att den publicerade snapshoten finns.");
      }
      const bytes = await response.arrayBuffer();
      if (bytes.byteLength !== publication.payload_bytes) {
        throw new Error("Snapshotens byteantal stämmer inte med latest.json.");
      }
      const digest = await crypto.subtle.digest("SHA-256", bytes);
      const actualSha256 = Array.from(new Uint8Array(digest))
        .map((value) => value.toString(16).padStart(2, "0")).join("");
      if (actualSha256 !== publication.payload_sha256) {
        throw new Error("Snapshotens SHA-256 stämmer inte med latest.json.");
      }
      const data = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
      if (data.observed_at_utc !== publication.inventory_observed_at_utc) {
        throw new Error("Snapshotens observationstid stämmer inte med latest.json.");
      }
      render(data, publication);
      authPanel.hidden = true;
      dashboard.hidden = false;
    } catch (error) {
      showAuthError("Kunde inte läsa den senaste verifierade projektögonblicksbilden: " + error.message +
        " Ingen projektdata visas. Kontrollera Microsoft-kontots läsbehörighet till project-manager-containern.");
    }
  };

  loginButton.addEventListener("click", async () => {
    loginButton.disabled = true;
    authMessage.textContent = "Öppnar Microsoft-inloggning …";
    try {
      const result = await msalApp.loginPopup({ scopes: [authConfig.storageScope] });
      msalApp.setActiveAccount(result.account);
      await loadPrivateSnapshot(result.account);
    } catch (error) {
      showAuthError("Inloggningen avbröts eller misslyckades: " + error.message);
    } finally {
      loginButton.disabled = false;
    }
  });

  logoutButton.addEventListener("click", async () => {
    const account = msalApp.getActiveAccount() || msalApp.getAllAccounts()[0];
    await msalApp.logoutPopup({ account, postLogoutRedirectUri: authConfig.redirectUri });
    setSignedOut();
  });

  const existingAccount = msalApp.getActiveAccount() || msalApp.getAllAccounts()[0];
  if (existingAccount) {
    msalApp.setActiveAccount(existingAccount);
    loadPrivateSnapshot(existingAccount);
  } else {
    setSignedOut();
  }
})();
