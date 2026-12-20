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
  const formatDate = (value, includeSeconds = false) => {
    if (!value) return "Okänd tid";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? "Okänd tid" : new Intl.DateTimeFormat("sv-SE", {
      dateStyle: "medium", timeStyle: includeSeconds ? "medium" : "short", timeZone: "Europe/Stockholm"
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
    setText("mail-task-summary", "Okänt antal – verifierad privat ärendeobservation saknas.");
    ["work-list", "mail-task-list", "ai-review-list", "priority-milestone-overview", "priority-backlog-list", "runs-list", "scheduled-runs-list", "recovered-runs-list", "failed-runs-list", "projects-list", "source-list", "source-evidence-list"].forEach((id) => empty(id, "Ingen verifierad live-data tillgänglig."));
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

  const planningMetrics = {
    ai_minutes: ["AI-arbetstid", "min"], owner_minutes: ["Ägartid", "min"], calendar_minutes: ["Kalendertid", "min"],
    input_tokens: ["Input-tokens", ""], output_tokens: ["Output-tokens", ""],
    extra_cost_ore: ["Tillkommande kostnad", "SEK"], monthly_cost_ore: ["Löpande kostnad", "SEK/mån"],
    runner_minutes: ["GitHub Actions", "min"], azure_compute_minutes: ["Azure compute", "min"],
    azure_storage_mib: ["Azure lagring", "MiB"], azure_transfer_mib: ["Azure datatrafik", "MiB"],
    local_cpu_minutes: ["Lokal CPU-tid", "min"], local_ram_mib: ["Lokal RAM", "MiB"], local_disk_mib: ["Lokal disk", "MiB"]
  };
  const planningPhases = {unassessed: "Ej bedömd fas", core: "Kärnfas (förslag)", mandatory: "Obligatorisk fas (förslag)", deferred_candidate: "Uppskjutbar kandidat – ej beslutad"};
  const planningConfidence = {unknown: "Okänd", low: "Låg", medium: "Medel", high: "Hög"};
  const planningDate = value => typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;
  const planningWeek = observedAt => {
    if (typeof observedAt !== "string" || !Number.isFinite(Date.parse(observedAt))) return null;
    const parts = new Intl.DateTimeFormat("sv-SE", {timeZone: "Europe/Stockholm", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23"}).formatToParts(new Date(observedAt));
    const get = key => parts.find(p => p.type === key)?.value;
    const day = get("year") + "-" + get("month") + "-" + get("day");
    if (!planningDate(day)) return null;
    const monday = new Date(day);
    monday.setUTCDate(monday.getUTCDate() - ((monday.getUTCDay()+6)%7) - (monday.getUTCDay() === 1 && Number(get("hour")) < 7 ? 7 : 0));
    return {day, monday: monday.toISOString().slice(0, 10)};
  };
  const validatedPlanning = task => {
    const p = task.planning;
    if (task.duplicate_id || p?.schema_version !== 1 || p.status !== "recorded" || !Array.isArray(p.rows) || !p.rows.length || p.rows.length > 27) return null;
    const milestones = task.milestones === undefined ? [] : validatedMilestones(task);
    if (!milestones) return null;
    const ids = new Set([task.id, ...milestones.map(m => m.id)]);
    const seen = new Set();
    const isObject = x => x !== null && typeof x === "object" && !Array.isArray(x);
    const valid = p.rows.every(r => {
      if (!isObject(r) || Object.keys(r).length !== 8 || !ids.has(r.id) || seen.has(r.id) ||
          !Object.hasOwn(planningPhases, r.phase) || !Object.hasOwn(planningConfidence, r.confidence) ||
          (r.recommended_priority !== null && !["P0","P1","P2","P3"].includes(r.recommended_priority)) ||
          (r.assessed_on !== null && !planningDate(r.assessed_on)) ||
          typeof r.reason !== "string" || !r.reason.trim() || r.reason.length > 500 || /[\u0000-\u001f]/.test(r.reason) ||
          !Array.isArray(r.evidence) || r.evidence.length > 5 || new Set(r.evidence).size !== r.evidence.length ||
          !r.evidence.every(v => validMilestoneEvidence(v) && v.length <= 500) || !isObject(r.estimates) ||
          (r.id === task.id && r.phase === "deferred_candidate")) return false;
      seen.add(r.id);
      if (!Object.entries(r.estimates).every(([k,v]) => Object.hasOwn(planningMetrics,k) &&
          (v === null || (Array.isArray(v) && v.length === 2 && v.every(n => Number.isSafeInteger(n) && n >= 0 && n <= 1e12) && v[0] <= v[1])))) return false;
      const hasEstimate = Object.values(r.estimates).some(v => v !== null);
      return !((hasEstimate && r.confidence === "unknown") ||
        ((r.phase !== "unassessed" || r.recommended_priority !== null || hasEstimate) && (!r.assessed_on || !r.evidence.length)));
    });
    return valid ? p.rows : null;
  };

  const validatedScoring = (task, rows) => {
    const scoring = task.planning?.scoring;
    if (scoring === undefined) return [];
    if (scoring?.status !== "recorded" || !Array.isArray(scoring.entries) || !scoring.entries.length ||
        scoring.entries.length > rows.length) return null;
    const byRow = new Map(rows.map(r => [r.id, r]));
    const milestones = task.milestones === undefined ? [] : validatedMilestones(task);
    if (!milestones) return null;
    const byMilestone = new Map(milestones.map(m => [m.id, m]));
    const seen = new Set();
    for (const e of scoring.entries) {
      if (!e || Object.keys(e).length !== 4 || !byRow.has(e.id) || seen.has(e.id) ||
          !["reviewable","blocked","unknown"].includes(e.readiness) || !e.factors ||
          Object.keys(e.factors).length !== 5 ||
          !["P","B","U","E","I"].every(k => Object.hasOwn(e.factors,k) &&
            (e.factors[k] === null || (Number.isInteger(e.factors[k]) && e.factors[k] >= 1 && e.factors[k] <= 5)))) return null;
      seen.add(e.id);
      const row = byRow.get(e.id), m = byMilestone.get(e.id), f = e.factors;
      const eligible = e.readiness === "reviewable" && row.assessed_on !== null && row.evidence.length > 0 &&
        row.confidence !== "unknown" && ["core","mandatory","deferred_candidate"].includes(row.phase) &&
        m && ["planned","partial","in_progress"].includes(m.status) &&
        m.dependencies.every(dep => byMilestone.get(dep)?.status === "verified") &&
        Object.values(f).every(v => v !== null);
      if (eligible ? (!e.score || Object.keys(e.score).length !== 2 ||
          e.score.numerator !== 2*f.P+2*f.B+f.U+f.E || e.score.denominator !== f.I) : e.score !== null) return null;
    }
    return scoring.entries;
  };
  const currentPlanning = (row, week, historical) => !historical && week && row.assessed_on &&
    row.assessed_on >= week.monday && row.assessed_on <= week.day;
  const displayScore = score => new Intl.NumberFormat("sv-SE", {maximumFractionDigits:2}).format(score.numerator/score.denominator);
  const renderWeekFocus = (overview, groups, week, historical) => {
    const allTasks = [...groups.values()].flat();
    if (!allTasks.some(t => t.planning?.scoring !== undefined)) return;
    const details = make("details","backlog-details");
    details.appendChild(make("summary","","Veckans poängbaserade beslutsunderlag"));
    details.appendChild(make("div","meta","Endast uttryckligen bedömda delmål; inte en fullständig ranking eller arbetsorder. P0 och grundprioriteter förblir styrande. Obligatoriska och uppskjutbara faser listas separat."));
    if (historical || !week) {
      details.appendChild(make("div","meta backlog-warning","Ingen aktuell översynsvecka verifierad – inga fokuskandidater visas."));
      overview.appendChild(details);
      return;
    }
    let scoredTasks = new Set(), candidateCount = 0;
    for (const [group,tasks] of groups) {
      if (!["P1","P2","P3"].includes(group)) continue;
      for (const phase of ["mandatory","core","deferred_candidate"]) {
        const candidates = [];
        for (const task of tasks) {
          const rows = validatedPlanning(task);
          const scores = rows && validatedScoring(task, rows);
          if (!scores) continue;
          for (const e of scores) {
            const row = rows.find(r => r.id === e.id);
            if (e.score && row.phase === phase && currentPlanning(row,week,historical)) {
              candidates.push({task,row,score:e.score});
              scoredTasks.add(task.id);
            }
          }
        }
        candidates.sort((a,b) => b.score.numerator*a.score.denominator-a.score.numerator*b.score.denominator || a.row.id.localeCompare(b.row.id));
        if (!candidates.length) continue;
        candidateCount += candidates.length;
        details.appendChild(make("strong","meta",group + " · " + planningPhases[phase]));
        for (const c of candidates) {
          const line = make("div","meta");
          addLink(line,c.task.source_url,c.row.id);
          line.appendChild(document.createTextNode(" · " + displayScore(c.score) + " poäng · " + c.row.reason));
          details.appendChild(line);
        }
      }
    }
    details.appendChild(make("div","meta",candidateCount + " fokuskandidater i " + scoredTasks.size + " av " + allTasks.length + " huvuduppgifter. Övriga är inte rankade; okänt eller utanför denna avgränsning är inte låg prioritet."));
    overview.appendChild(details);
  };

  const renderPlanning = (item, task, week, historical) => {
    if (task.planning === undefined) {
      item.appendChild(make("div", "meta", "Planeringsunderlag ej angivet – resursåtgång och prioriteringsförslag okända."));
      return;
    }
    const rows = validatedPlanning(task);
    if (!rows) {
      item.appendChild(make("div", "meta backlog-warning", "Planeringsunderlag ogiltigt eller tvetydigt – inga förslag eller estimat visas."));
      return;
    }
    const details = make("details", "backlog-details");
    details.appendChild(make("summary", "", "Resursplanering och aktuella prioriteringsförslag (" + rows.length + " registrerade rader)"));
    details.appendChild(make("div", "meta", "Grundprioritet och uppgiftsstatus är oförändrade. Förslag är inte ägarbeslut; ingen totalsummering av huvuduppgift och delmål."));
    const scoring = validatedScoring(task, rows);
    if (scoring === null) details.appendChild(make("div", "meta backlog-warning", "Poängunderlag ogiltigt – inga poäng används."));
    for (const r of rows) {
      const current = !historical && week && r.assessed_on && r.assessed_on <= week.day && r.assessed_on >= week.monday;
      const future = week && r.assessed_on && r.assessed_on > week.day;
      const row = make("div", "item");
      row.appendChild(make("strong", "", r.id + " · " + planningPhases[r.phase]));
      row.appendChild(make("div", "meta", "Prioriteringsförslag: " + (future ? "Okänt – framtida bedömning" : r.recommended_priority || "Okänt") +
        " · " + (current ? "Bedömd denna översynsvecka" : r.assessed_on ? "Historisk/ej aktuell bedömning – ompröva" : "Ej bedömd") +
        (r.assessed_on ? " · " + r.assessed_on : "")));
      row.appendChild(make("div", "meta", "Motivering: " + r.reason + " · Tillförlitlighet: " + planningConfidence[r.confidence]));
      const scored = scoring?.find(e => e.id === r.id);
      if (scored) row.appendChild(make("div", "meta", "Vägledande poäng (2P+2B+U+E)/I: " + (current && scored.score ? displayScore(scored.score) : "Okänd/ej aktuell") + " · Ingen prioritet ändrad."));
      const formatter = new Intl.NumberFormat("sv-SE", {maximumFractionDigits: 2});
      for (const [k,[label,unit]] of Object.entries(planningMetrics)) {
        const v = future ? null : r.estimates[k];
        const converted = n => formatter.format(k.endsWith("_ore") ? n / 100 : n);
        row.appendChild(make("div", "meta", label + ": " + (v == null ? "Okänt" : converted(v[0]) + (v[0] === v[1] ? "" : "–" + converted(v[1])) + (unit ? " " + unit : ""))));
      }
      for (const href of r.evidence) {const link = make("div", "meta"); addLink(link, href, "Planeringsevidens"); row.appendChild(link);}
      details.appendChild(row);
    }
    item.appendChild(details);
  };

  const renderInventoryWeekReview = (overview, backlog, review, observedAt, week, historical) => {
    if (review === undefined) return; // Old immutable snapshots remain readable.
    const unavailable = () => overview.appendChild(make("div","meta backlog-warning",
      "Ordinarie veckokontroll: inte aktuellt verifierad – inget nytt prioriteringsbeslut."));
    if (historical || !week || !review || review.schema_version !== 1 ||
        review.status !== "partial_coverage" || review.reason !== "explicit_inputs_only" ||
        review.week_start_local !== week.monday || typeof review.observed_at_utc !== "string" ||
        Date.parse(review.observed_at_utc) !== Date.parse(observedAt) ||
        typeof backlog.source_commit !== "string" || !/^[a-f0-9]{40}$/.test(backlog.source_commit) ||
        review.backlog_blob_sha !== backlog.source_commit || !Array.isArray(review.entries)) {
      unavailable(); return;
    }
    if (backlog.tasks.some(t => t.milestones !== undefined && !Array.isArray(t.milestones))) { unavailable(); return; }
    const ids = backlog.tasks.flatMap(t => (t.milestones || []).map(m => m?.id));
    const permitted = new Set(["ambiguous","outside_focus","verified","blocked","invalid",
      "unassessed","future","stale","candidate","insufficient_inputs"]);
    const byId = new Set(ids);
    const seen = new Set();
    if (ids.some(id => typeof id !== "string") || ids.length !== byId.size || review.entries.length !== ids.length ||
        !review.entries.every(e => {
          if (!e || !byId.has(e.id) || seen.has(e.id) || !permitted.has(e.state)) return false;
          seen.add(e.id); return true;
        })) { unavailable(); return; }
    const count = state => review.entries.filter(e => e.state === state).length;
    overview.appendChild(make("div","meta",
      "Ordinarie veckokontroll: " + ids.length + " delmål klassificerade · " + count("stale") +
      " behöver ny veckobedömning · " + (count("unassessed") + count("insufficient_inputs")) +
      " saknar tillräckligt underlag. Inga nya faktorer eller prioriteter har beslutats."));
  };

  const renderPriorityProposals = (overview, backlog, catalog, observedAt, week, historical) => {
    if (catalog === undefined) return;
    const unavailable = () => overview.appendChild(make("div","meta backlog-warning",
      "Beslutsförslag: inte aktuellt verifierade."));
    if (historical || !week || !catalog || catalog.schema_version !== 1 ||
        catalog.status !== "partial_coverage" || catalog.week_start_local !== week.monday ||
        typeof catalog.observed_at_utc !== "string" ||
        Date.parse(catalog.observed_at_utc) !== Date.parse(observedAt) ||
        typeof backlog.source_commit !== "string" || !/^[a-f0-9]{40}$/.test(backlog.source_commit) ||
        catalog.backlog_blob_sha !== backlog.source_commit || !Array.isArray(catalog.proposals)) {
      unavailable(); return;
    }
    const priorities = ["P1","P2","P3"], expected = new Map(), hashes = new Set(), ids = new Set();
    for (const task of backlog.tasks) {
      const base = String(task.priority || "").match(/^P[1-3](?=\s|$)/i)?.[0].toUpperCase();
      if (!base) continue;
      const rows = validatedPlanning(task), scores = rows && validatedScoring(task, rows);
      if (!scores) continue;
      for (const e of scores) {
        const row = rows.find(r => r.id === e.id);
        if (e.score && currentPlanning(row,week,historical) && priorities.includes(row.recommended_priority))
          expected.set(e.id,{row,base});
      }
    }
    const valid = catalog.proposals.length === expected.size && catalog.proposals.every(p => {
      if (!p || typeof p.proposal_id !== "string" || !/^[a-f0-9]{64}$/.test(p.proposal_id) ||
          hashes.has(p.proposal_id) || ids.has(p.id) || !expected.has(p.id)) return false;
      const {row,base} = expected.get(p.id);
      const scope = row.phase !== "deferred_candidate" && priorities.indexOf(row.recommended_priority) <= priorities.indexOf(base)
        ? "accept_planning_only" : "review_only";
      if (p.schema_version !== 1 || p.week_start_local !== week.monday || p.backlog_blob_sha !== backlog.source_commit ||
          p.base_priority !== base || p.recommended_priority !== row.recommended_priority || p.phase !== row.phase ||
          p.assessed_on !== row.assessed_on || p.disposition_scope !== scope ||
          typeof p.expires_at_utc !== "string" || !(Date.parse(p.expires_at_utc) > Date.parse(observedAt))) return false;
      hashes.add(p.proposal_id); ids.add(p.id); return true;
    });
    if (!valid) { unavailable(); return; }
    const details = make("details","backlog-details");
    details.appendChild(make("summary","","Revisionsbundna beslutsförslag (" + expected.size + ")"));
    details.appendChild(make("div","meta","Endast förslag. Ägarbeslut och lås är inte anslutna till denna vy."));
    for (const p of catalog.proposals) {
      details.appendChild(make("div","meta",p.id + " · " + p.base_priority + " → " + p.recommended_priority +
        (p.disposition_scope === "review_only" ? " · Kräver separat bedömning" : " · Planeringsförslag")));
      details.appendChild(make("div","meta","Förslags-ID: " + p.proposal_id));
    }
    overview.appendChild(details);
  };

  const renderPriorityBacklog = (backlog, observedAt = null, historical = true, review = undefined, catalog = undefined) => {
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
    const week = planningWeek(observedAt);
    backlogSummary.textContent += week ? " · Översynsvecka fr.o.m. " + week.monday + " (måndag 07:00 svensk tid)" : " · Översynsvecka okänd";
    if (historical) backlogSummary.textContent += " · Planeringsförslag ej aktuell verifiering";
    const groups = new Map([["P0", []], ["P1", []], ["P2", []], ["P3", []], ["Övrig / okänd prioritet", []]]);
    backlog.tasks.forEach((task) => {
      const match = String(task.priority || "").match(/^P[0-3](?=\s|$)/i);
      groups.get(match ? match[0].toUpperCase() : "Övrig / okänd prioritet").push(task);
    });
    renderMilestoneOverview(overview, groups);
    renderInventoryWeekReview(overview, backlog, review, observedAt, week, historical);
    renderWeekFocus(overview, groups, week, historical);
    renderPriorityProposals(overview, backlog, catalog, observedAt, week, historical);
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
        renderPlanning(item, task, week, historical);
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

  // Separate source coverage; neither source represents a disposition.
  // Never query GitHub from the browser or read report bodies.
  const renderAIReviews = (data, partial, stale) => {
    const list = byId("ai-review-list");
    const unavailable = () => {
      setText("ai-review-summary", "Okänt antal – ingen tillräcklig verifierad ärendeobservation.");
      empty("ai-review-list", "Kontrollera GitHub-inkorgen manuellt.");
    };
    const matches = data.projects.filter(p => p.repository === "dahlinrobert-lgtm/Skog");
    if (partial || matches.length !== 1 || matches[0].status !== "success" ||
        !Array.isArray(matches[0].open_work_items)) return unavailable();
    const items = matches[0].open_work_items;
    if (items.some(item => !item || !["issue", "pull_request"].includes(item.kind) ||
        typeof item.title !== "string" || item.state !== "open" ||
        !Number.isSafeInteger(item.number) || item.number <= 0) ||
        new Set(items.map(item => item.number)).size !== items.length) return unavailable();
    const reviews = items.filter(item => item.kind === "issue" && item.title.startsWith("[AI-REVIEW]"))
      .sort((a,b) => b.number - a.number);
    const intake = data.ai_review_intake;
    const externalRepo = "dahlinrobert-lgtm/skogssikt-ai-reviews";
    const valid = intake && intake.schema_version === 1 && intake.repository === externalRepo &&
      intake.observed_at_utc === data.observed_at_utc && ["success", "partial"].includes(intake.status) &&
      Array.isArray(intake.items) && intake.items.length <= 50 &&
      intake.items.every(item => item && Number.isSafeInteger(item.number) && item.number > 0 &&
        typeof item.review_id === "string" && /^AI-REVIEW-[0-9]{8}-[0-9]{3}(?:-[A-Z0-9]{1,24}){0,3}$/.test(item.review_id) &&
        typeof item.head_sha === "string" && /^[a-f0-9]{40}$/.test(item.head_sha) &&
        typeof item.updated_at === "string" && item.updated_at) &&
      new Set(intake.items.map(item => item.number)).size === intake.items.length &&
      new Set(intake.items.map(item => item.review_id)).size === intake.items.length;
    const external = valid ? [...intake.items].sort((a,b) => b.number - a.number) : [];
    const extComplete = valid && intake.status === "success";
    list.replaceChildren();
    setText("ai-review-summary", reviews.length + " öppna Skog-ärenden · Granskningsrepo: " +
      (extComplete ? external.length + " öppna gransknings-PR" :
        external.length ? "partiell, " + external.length + " observerade PR" : "okänt antal (saknad/partiell observation)") +
      " · " + (stale ? "historisk snapshot" : "snapshot") + " · " + formatDate(data.observed_at_utc) +
      ". Poster är inte attesterade granskningsresultat.");
    external.slice(0, 25).forEach(item => renderItem(list,
      "Granskningsrepo PR #" + item.number + " · " + item.review_id,
      "Uppdaterad " + formatDate(item.updated_at) + " · Head " + item.head_sha.slice(0, 12),
      "UTKAST · Öppen PR", "", "https://github.com/" + externalRepo + "/pull/" + item.number));
    reviews.slice(0, Math.max(0, 25 - external.length)).forEach(item => renderItem(list,
      "#" + item.number + " · " + item.title, "Uppdaterad " + formatDate(item.updated_at),
      "Öppet ärende", "", "https://github.com/dahlinrobert-lgtm/Skog/issues/" + item.number));
    if (!reviews.length && !external.length) empty("ai-review-list",
      extComplete ? "Inga öppna granskningsposter i de två observerade kanalerna." :
      "Inga öppna Skog-ärenden; granskningsrepots status är inte verifierad.");
    const observedCount = reviews.length + external.length;
    if (observedCount > 25) list.appendChild(make("div", "meta", "Visar 25 av " + observedCount + " observerade öppna poster."));
  };

  // Mail-derived tasks are owner-reviewed private issues, not raw Gmail messages.
  const MAIL_REPO = "dahlinrobert-lgtm/skogskoll-project-manager-history";
  const MAIL_TITLE = /^\[PM-MAIL\]\[(P[012])\]\[(NO-DATE|\d{4}-\d{2}-\d{2})\] ([^\r\n]{1,160})$/;
  const mailTasks = data => {
    const matches = data.projects.filter(p => p?.repository === MAIL_REPO);
    if (matches.length !== 1 || matches[0].private !== true ||
        matches[0].status !== "success" || !Array.isArray(matches[0].open_work_items)) return null;
    const items = matches[0].open_work_items;
    if (items.some(i => !i || !["issue", "pull_request"].includes(i.kind) ||
        i.state !== "open" || !Number.isSafeInteger(i.number) || i.number <= 0 ||
        typeof i.title !== "string") ||
        new Set(items.map(i => i.number)).size !== items.length) return null;
    const rows = [];
    for (const i of items) {
      if (i.kind !== "issue" || !i.title.startsWith("[PM-MAIL]")) continue;
      const match = MAIL_TITLE.exec(i.title);
      const expected = "https://github.com/" + MAIL_REPO + "/issues/" + i.number;
      if (!match || i.html_url !== expected ||
          (match[2] !== "NO-DATE" && !planningDate(match[2]))) return null;
      rows.push({number:i.number, priority:match[1], due:match[2], title:match[3], url:expected});
    }
    return rows.sort((a,b) => a.priority.localeCompare(b.priority) ||
      (a.due === "NO-DATE" ? "9999-12-31" : a.due).localeCompare(b.due === "NO-DATE" ? "9999-12-31" : b.due) ||
      b.number-a.number);
  };
  const renderMailTasks = (data, partial, stale) => {
    const list = byId("mail-task-list");
    const rows = mailTasks(data);
    if (!rows) {
      setText("mail-task-summary", "Okänt antal – verifierad privat ärendeobservation saknas.");
      empty("mail-task-list", "Kontrollera privata GitHub-ärenden manuellt.");
      return;
    }
    list.replaceChildren();
    setText("mail-task-summary", rows.length + " öppna anmälda uppgifter i snapshoten" +
      (partial || stale ? " · Historisk eller partiell observation; aktuell status ej verifierad." : ".") +
      " · " + formatDate(data.observed_at_utc));
    if (!rows.length) empty("mail-task-list", "Inga matchande öppna ärenden i denna snapshot; detta är inte en komplett Gmail-inventering.");
    for (const r of rows) {
      renderItem(list, r.title, "Privat ärende #" + r.number +
        (r.due === "NO-DATE" ? " · Inget satt förfallodatum" : " · Förfallodatum enligt ärendet: " + r.due),
        r.priority === "P0" ? "P0 · Brådskande" : r.priority === "P1" ? "P1 · Hög" : "P2 · Normal",
        r.priority === "P0" ? "blocked" : r.priority === "P1" ? "next" : "", r.url);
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
    const imported = new Set((mailTasks(data) || []).map(r => r.number));
    const generalWork = work.filter(i => !(i.project.repository === MAIL_REPO && i.kind === "issue" && imported.has(i.number)));
    generalWork.sort((a,b) => String(b.updated_at || "").localeCompare(String(a.updated_at || "")));
    if (!generalWork.length) empty("work-list", "Inga övriga öppna PR:er eller ärenden i snapshoten.");
    else generalWork.slice(0, 25).forEach((item) => {
      const kind = item.kind === "pull_request" ? "PR" : "Ärende";
      renderItem(workEl, item.project.project_name + " · " + kind + " #" + item.number + " · " + (item.title || "Utan rubrik"),
        "Uppdaterad " + formatDate(item.updated_at) + (item.assignees?.length ? " · Tilldelad: " + item.assignees.join(", ") : ""),
        item.draft ? "Utkast" : "Öppen", "", item.html_url);
    });
    if (generalWork.length > 25) workEl.appendChild(make("div", "meta", "Visar 25 av " + generalWork.length + " övriga öppna poster."));

    renderMailTasks(data, partial, stale);
    renderAIReviews(data, partial, stale);
    renderPriorityBacklog(data.priority_backlog, data.observed_at_utc, partial || stale, data.weekly_planning_review, data.priority_proposals);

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

  // PM-029: browser read cadence, not a source collection schedule.
  const stockholmClock = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Europe/Stockholm", weekday: "short", hour: "2-digit",
    minute: "2-digit", second: "2-digit", hourCycle: "h23"
  });
  const pollDelay = (now) => {
    const parts = Object.fromEntries(stockholmClock.formatToParts(now).map(p => [p.type, p.value]));
    const hour = Number(parts.hour);
    const weekend = parts.weekday === "Sat" || parts.weekday === "Sun";
    const active = hour < 1 || hour >= (weekend ? 10 : 16);
    const elapsed = (Number(parts.minute) * 60 + Number(parts.second)) * 1000 + now.getMilliseconds();
    // In inactive hours wake at the next local hour, including the active-window boundary.
    // Avoid an immediate retry if a response completed just before the boundary.
    return active ? 60_000 : Math.max(1000, 3_600_000 - elapsed);
  };
  const publicationTime = (value) => {
    if (typeof value !== "string" || !/(?:Z|[+-]\d{2}:\d{2})$/.test(value)) return NaN;
    return Date.parse(value);
  };
  const validatePublication = (publication) => {
    const runId = String(publication?.source_workflow_run_id ?? "");
    const expectedPayload = "snapshots/" + runId + "/dashboard-data.json";
    const expectedManifest = "snapshots/" + runId + "/manifest.json";
    if (publication?.latest_schema_version !== 1 ||
        publication.snapshot_type !== "read_only_github_inventory" ||
        !/^[1-9]\d{0,19}$/.test(runId) ||
        (typeof publication.source_workflow_run_id === "number" &&
          !Number.isSafeInteger(publication.source_workflow_run_id)) ||
        publication.payload_blob !== expectedPayload ||
        publication.manifest_blob !== expectedManifest ||
        !Number.isSafeInteger(publication.payload_bytes) || publication.payload_bytes <= 0 ||
        !/^[a-f0-9]{64}$/.test(publication.payload_sha256 || "") ||
        !Number.isFinite(publicationTime(publication.inventory_observed_at_utc)) ||
        !Number.isFinite(publicationTime(publication.published_at_utc)) ||
        publicationTime(publication.inventory_observed_at_utc) > Date.now() + 300_000) {
      throw new Error("latest.json har fel schema eller en ogiltig snapshotreferens.");
    }
    return runId;
  };
  const comparePublication = (previous, next) => {
    const nextId = validatePublication(next);
    if (!previous) return "new";
    const previousId = validatePublication(previous);
    if (nextId === previousId) {
      const fields = ["payload_blob", "manifest_blob", "payload_bytes", "payload_sha256",
        "inventory_observed_at_utc", "published_at_utc"];
      if (fields.some(k => previous[k] !== next[k])) {
        throw new Error("En tidigare verifierad run har fått annan metadata.");
      }
      return "same";
    }
    if (BigInt(nextId) <= BigInt(previousId) ||
        publicationTime(next.inventory_observed_at_utc) <= publicationTime(previous.inventory_observed_at_utc)) {
      throw new Error("latest.json pekar på en äldre eller icke jämförbar observation.");
    }
    return "new";
  };
  const validateCompleteSnapshot = (data, publication) => {
    const object = value => value !== null && typeof value === "object" && !Array.isArray(value);
    const distinct = (rows, key) => rows.every(r => object(r) && typeof r[key] === "string" && r[key].trim()) &&
      new Set(rows.map(r => r[key])).size === rows.length;
    const registry = data?.source_registry;
    const backlog = data?.priority_backlog;
    if (data?.schema_version !== 1 || data.snapshot_type !== "read_only_github_inventory" ||
        data.status !== "success" || data.observed_at_utc !== publication.inventory_observed_at_utc ||
        !Number.isSafeInteger(data.expected_repositories) || data.expected_repositories <= 0 ||
        data.successful_repositories !== data.expected_repositories || data.failed_repositories !== 0 ||
        !Array.isArray(data.errors) || data.errors.length !== 0 ||
        data.security?.read_only !== true || data.security?.no_repository_writes !== true ||
        data.security?.no_secrets_in_output !== true ||
        !Array.isArray(data.projects) || data.projects.length !== data.expected_repositories ||
        !distinct(data.projects, "project_id") || !distinct(data.projects, "repository") ||
        !data.projects.every(p => p.status === "success" && Array.isArray(p.open_work_items) &&
          p.open_work_items.every(object) && Array.isArray(p.latest_workflow_runs) && p.latest_workflow_runs.every(object)) ||
        registry?.schema_version !== 1 || registry.status !== "success" ||
        registry.source_repository !== "dahlinrobert-lgtm/Skog" || registry.source_ref !== "main" ||
        registry.source_path !== "data-platform/config/sources.yml" ||
        !Array.isArray(registry.sources) || !registry.sources.length ||
        registry.expected_sources !== registry.sources.length || !distinct(registry.sources, "source_id") ||
        !registry.sources.every(r => r.operations == null || object(r.operations)) ||
        backlog?.status !== "success" || !Array.isArray(backlog.tasks) ||
        backlog.task_count !== backlog.tasks.length || !backlog.tasks.every(object)) {
      throw new Error("Den publicerade inventeringen är ofullständig eller har fel schema.");
    }
  };

  const authConfig = window.PROJECT_MANAGER_AUTH;
  const authPanel = byId("auth-panel");
  const dashboard = byId("dashboard-content");
  const loginButton = byId("login-button");
  const logoutButton = byId("logout-button");
  const authMessage = byId("auth-message");
  const accessState = byId("access-state");
  const refreshNotice = byId("refresh-notice");
  const refreshButton = byId("refresh-button");
  let session = null;

  const setRefreshBusy = busy => {
    refreshButton.disabled = busy || !session;
    refreshButton.setAttribute("aria-busy", String(busy));
    refreshButton.textContent = busy ? "Kontrollerar …" : "Kontrollera nu";
  };

  const discardView = () => {
    dashboard.hidden = true;
    showError("Ingen verifierad live-data tillgänglig.");
    for (const id of ["metric-projects", "metric-work", "metric-failed", "metric-success"])
      setText(id, "—");
    for (const id of ["priority-backlog-summary", "source-registry-summary", "source-evidence-summary", "ai-review-summary", "mail-task-summary"])
      setText(id, "Inväntar verifierad data.");
    refreshNotice.textContent = "";
  };
  const stopSession = () => {
    const previous = session;
    session = null;
    if (previous) {
      clearTimeout(previous.timer);
      previous.controller?.abort();
      previous.last = null;
    }
    setRefreshBusy(false);
    discardView();
  };
  const showAuthError = (message) => {
    stopSession();
    accessState.textContent = "Åtkomst behöver verifieras";
    authMessage.textContent = message;
    authPanel.hidden = false;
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
    stopSession();
    accessState.textContent = "Inte inloggad";
    loginButton.hidden = false;
    loginButton.textContent = "Logga in";
    logoutButton.hidden = true;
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
  const isCurrent = current => session === current;
  const requireCurrent = current => {
    if (!isCurrent(current)) throw new Error("Avslutad session.");
  };
  const getStorageToken = async (current, interactive) => {
    const request = { scopes: [authConfig.storageScope], account: current.account };
    try {
      return await msalApp.acquireTokenSilent(request);
    } catch (error) {
      // Only a user-initiated login can open an authentication popup.
      requireCurrent(current);
      if (interactive && error instanceof window.msal.InteractionRequiredAuthError) {
        return await msalApp.acquireTokenPopup(request);
      }
      throw error;
    }
  };
  class AccessFailure extends Error {}
  const readResponse = async (url, headers, signal) => {
    const response = await fetch(url, {method: "GET", cache: "no-store", redirect: "error", headers, signal});
    if (response.status === 401 || response.status === 403) throw new AccessFailure("Azure nekade åtkomst.");
    if (!response.ok) throw new Error("Azure svarade med HTTP " + response.status + ".");
    return response;
  };
  const renderVerified = (current, entry) => {
    // Restore the last verified view if a candidate render fails after a partial DOM update.
    try {
      render(entry.data, entry.publication);
      current.last = entry;
      current.stale = Date.now() - publicationTime(entry.data.observed_at_utc) > 86_400_000;
    } catch (error) {
      if (!current.last) throw error;
      try {
        render(current.last.data, current.last.publication);
      } catch (_) {
        throw new AccessFailure("Den verifierade vyn kunde inte återställas.");
      }
      throw error;
    }
  };
  const updateAge = current => {
    const stale = Date.now() - publicationTime(current.last.data.observed_at_utc) > 86_400_000;
    if (stale !== current.stale) renderVerified(current, current.last);
  };
  const schedule = current => {
    if (!isCurrent(current)) return;
    clearTimeout(current.timer);
    current.timer = setTimeout(() => refresh(current, false), pollDelay(new Date()));
  };
  const refresh = async (current, interactive) => {
    if (!isCurrent(current) || current.busy) return;
    clearTimeout(current.timer);
    current.busy = true;
    setRefreshBusy(true);
    refreshNotice.className = "meta";
    refreshNotice.textContent = "Kontrollerar senaste publicerade snapshot …";
    let tokenVerified = false;
    let timeout;
    try {
      const tokenResult = await getStorageToken(current, interactive);
      requireCurrent(current);
      if (typeof tokenResult?.accessToken !== "string" || !tokenResult.accessToken ||
          tokenResult.account?.homeAccountId !== current.account.homeAccountId ||
          tokenResult.account?.tenantId !== current.account.tenantId) throw new AccessFailure("Kontot kunde inte verifieras.");
      tokenVerified = true;
      const headers = {
        "Authorization": "Bearer " + tokenResult.accessToken,
        "x-ms-date": new Date().toUTCString(),
        "x-ms-version": authConfig.storageApiVersion
      };
      current.controller = new AbortController();
      const controller = current.controller;
      timeout = setTimeout(() => controller.abort(), 30_000);
      const pointerResponse = await readResponse(authConfig.latestUrl, headers, controller.signal);
      const publication = await pointerResponse.json();
      requireCurrent(current);
      if (controller.signal.aborted) throw new Error("Tidsgränsen för snapshotläsning överskreds.");
      const comparison = comparePublication(current.last?.publication, publication);
      if (comparison === "new") {
        const containerUrl = authConfig.containerUrl.replace(/\/+$/, "");
        const payloadUrl = new URL(publication.payload_blob, containerUrl + "/");
        if (payloadUrl.origin !== new URL(containerUrl).origin ||
            !payloadUrl.href.startsWith(containerUrl + "/snapshots/")) {
          throw new Error("Snapshotreferensen ligger utanför den konfigurerade Azure-containern.");
        }
        const response = await readResponse(payloadUrl.href, headers, controller.signal);
        const bytes = await response.arrayBuffer();
        requireCurrent(current);
        if (bytes.byteLength !== publication.payload_bytes) throw new Error("Snapshotens byteantal stämmer inte.");
        const digest = await crypto.subtle.digest("SHA-256", bytes);
        const actualSha256 = Array.from(new Uint8Array(digest))
          .map(value => value.toString(16).padStart(2, "0")).join("");
        requireCurrent(current);
        if (controller.signal.aborted || actualSha256 !== publication.payload_sha256)
          throw new Error("Snapshotens SHA-256 eller tidsgräns stämmer inte.");
        const data = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
        validateCompleteSnapshot(data, publication);
        renderVerified(current, {data, publication});
      } else {
        updateAge(current);
      }
      authPanel.hidden = true;
      dashboard.hidden = false;
      refreshNotice.className = "meta";
      refreshNotice.textContent = "Senast kontrollerad: " + formatDate(new Date(), true) +
        (comparison === "new" ? " · Ny snapshot inläst." : " · Ingen ny snapshot publicerad.") +
        " Automatisk kontroll varje minut under aktiva tider, annars varje timme.";
    } catch (error) {
      if (!isCurrent(current)) return;
      if (!tokenVerified || error instanceof AccessFailure || !current.last) {
        showAuthError("Åtkomst eller en första komplett verifierad snapshot kunde inte bekräftas. Ingen projektdata visas. Logga in igen.");
        return;
      }
      // A transient read/validation failure is not a new snapshot or evidence of deletion.
      try {
        updateAge(current);
      } catch (_) {
        showAuthError("Den tidigare verifierade vyn kunde inte återställas. Ingen projektdata visas.");
        return;
      }
      refreshNotice.className = "notice bad";
      refreshNotice.textContent = "Uppdateringen misslyckades " + formatDate(new Date(), true) +
        ". Visar den senast verifierade snapshoten (observerad " +
        formatDate(current.last.data.observed_at_utc) + "). Ny kontroll enligt schemat.";
    } finally {
      clearTimeout(timeout);
      if (isCurrent(current)) {
        current.controller = null;
        current.busy = false;
        setRefreshBusy(false);
        schedule(current);
      }
    }
  };
  const startSession = (account, interactive) => {
    stopSession();
    if (!account?.homeAccountId || !account?.tenantId) {
      showAuthError("Kontots identitet kunde inte verifieras. Logga in igen.");
      return;
    }
    const current = {account, timer: null, controller: null, busy: false, last: null, stale: false};
    session = current;
    setSignedIn(account);
    authMessage.textContent = "Hämtar behörighet för Azure Storage …";
    return refresh(current, interactive);
  };

  refreshButton.addEventListener("click", () => { if (session) refresh(session, false); });
  loginButton.addEventListener("click", async () => {
    loginButton.disabled = true;
    logoutButton.disabled = true;
    stopSession();
    authMessage.textContent = "Öppnar Microsoft-inloggning …";
    try {
      const result = await msalApp.loginPopup({ scopes: [authConfig.storageScope] });
      msalApp.setActiveAccount(result.account);
      await startSession(result.account, true);
    } catch (_) {
      showAuthError("Inloggningen avbröts eller misslyckades.");
    } finally {
      loginButton.disabled = false;
      logoutButton.disabled = false;
    }
  });
  logoutButton.addEventListener("click", async () => {
    const account = msalApp.getActiveAccount() || msalApp.getAllAccounts()[0];
    // Invalidate immediately, even if the logout popup is delayed or fails.
    setSignedOut();
    loginButton.disabled = true;
    logoutButton.disabled = true;
    try {
      await msalApp.logoutPopup({ account, postLogoutRedirectUri: authConfig.redirectUri });
    } catch (_) {
      authMessage.textContent = "Utloggningen kunde inte bekräftas. Projektdata är dolda. Logga in igen vid behov.";
    } finally {
      loginButton.disabled = false;
      logoutButton.disabled = false;
    }
  });

  const existingAccount = msalApp.getActiveAccount() || msalApp.getAllAccounts()[0];
  if (existingAccount) {
    msalApp.setActiveAccount(existingAccount);
    startSession(existingAccount, false);
  } else {
    setSignedOut();
  }
})();
