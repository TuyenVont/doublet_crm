/**
 * n8n Code Node: DoubleT CRM Lead Scoring & Task Payload Builder (R3-02, SM-06)
 *
 * Dual-mode:
 *  - Exported helpers for Node.js unit testing (`module.exports`)
 *  - Executable n8n Code Node entrypoint when `$input` is defined
 */

const EXCLUDED_ASSIGNEES = new Set(["woo-integration@example.com"]);
const OPEN_TASK_STATUSES = new Set(["Backlog", "Todo", "In Progress"]);
const FORBIDDEN_TASK_FIELDS = new Set([
  "callback_call_log",
  "callback_result",
  "callback_notes",
]);

const LEAD_STATUS_WEIGHTS = {
  NEW: 5,
  NURTURE: 5,
  CONTACTED: 15,
  QUALIFIED: 25,
  CONVERTED: 30,
};

const FORCED_ZERO_STATUSES = new Set(["UNQUALIFIED", "JUNK"]);

const POLICY_DEFAULTS = {
  warm_threshold: 40,
  hot_threshold: 70,
  warm_sla_hours: 24,
  hot_sla_hours: 4,
  enable_ai_copilot: true,
  enable_telegram_alert: false,
};

// Policy is owned by the CRM and arrives in body.policy. Invalid or missing values fall back to defaults.
function normalizePolicy(rawPolicy) {
  const raw = rawPolicy && typeof rawPolicy === "object" ? rawPolicy : {};
  const num = (value, fallback, min) => {
    const n = Number(value);
    return value !== null && value !== "" && Number.isFinite(n) && n >= min ? n : fallback;
  };
  const policy = {
    warm_threshold: num(raw.warm_threshold, POLICY_DEFAULTS.warm_threshold, 0),
    hot_threshold: num(raw.hot_threshold, POLICY_DEFAULTS.hot_threshold, 0),
    warm_sla_hours: num(raw.warm_sla_hours, POLICY_DEFAULTS.warm_sla_hours, 1),
    hot_sla_hours: num(raw.hot_sla_hours, POLICY_DEFAULTS.hot_sla_hours, 1),
    enable_ai_copilot: raw.enable_ai_copilot === undefined ? true : Boolean(raw.enable_ai_copilot),
    enable_telegram_alert: raw.enable_telegram_alert === undefined ? false : Boolean(raw.enable_telegram_alert),
  };
  if (!(policy.warm_threshold < policy.hot_threshold && policy.hot_threshold <= 100)) {
    policy.warm_threshold = POLICY_DEFAULTS.warm_threshold;
    policy.hot_threshold = POLICY_DEFAULTS.hot_threshold;
  }
  return policy;
}

// Optional out-of-band Manager alert: Lead code, score tier and CRM link only. No customer data.
function buildTelegramAlert({ policy, tier, leadName, crmUrl }) {
  const send = Boolean(policy && policy.enable_telegram_alert && tier === "Hot" && leadName);
  const link = typeof crmUrl === "string" && /^https?:\/\//.test(crmUrl) ? crmUrl : "";
  return {
    send_telegram: send,
    telegram_text: send ? `DoubleT CRM - ${tier} Lead ${leadName}${link ? "\n" + link : ""}` : "",
  };
}

function asCleanString(value) {
  if (typeof value !== "string") {
    return "";
  }
  return value.trim();
}

function pad2(num) {
  return String(num).padStart(2, "0");
}

function formatDateTime(dateInput) {
  const d = dateInput instanceof Date ? dateInput : new Date(dateInput);
  return (
    `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())} ` +
    `${pad2(d.getHours())}:${pad2(d.getMinutes())}:${pad2(d.getSeconds())}`
  );
}

function addHours(baseDate, hours) {
  const d = baseDate instanceof Date ? new Date(baseDate.getTime()) : new Date(baseDate);
  d.setTime(d.getTime() + hours * 60 * 60 * 1000);
  return d;
}

function normalizePayload(rawInput) {
  const input = rawInput && typeof rawInput === "object" ? rawInput : {};
  const rawLead = input.lead && typeof input.lead === "object" ? input.lead : {};
  const rawQuotations = Array.isArray(input.quotations) ? input.quotations : [];

  const lead = {
    name: asCleanString(rawLead.name),
    first_name: asCleanString(rawLead.first_name),
    last_name: asCleanString(rawLead.last_name),
    phone: asCleanString(rawLead.phone),
    email: asCleanString(rawLead.email),
    company_name: asCleanString(rawLead.company_name),
    source: asCleanString(rawLead.source),
    status: asCleanString(rawLead.status).toUpperCase() || "NEW",
    lead_owner: asCleanString(rawLead.lead_owner),
    notes: asCleanString(rawLead.notes),
    converted_deal: asCleanString(rawLead.converted_deal),
  };

  const quotations = rawQuotations
    .filter((q) => q && typeof q === "object")
    .map((q) => ({
      name: asCleanString(q.name),
      status: asCleanString(q.status),
      approval_status: asCleanString(q.approval_status),
      grand_total: Number(q.grand_total) || 0,
    }));

  return {
    event: asCleanString(input.event) || "lead.scoring.requested",
    lead,
    quotations,
  };
}

function quotationWeight(quotation) {
  if (!quotation || typeof quotation !== "object") {
    return 0;
  }
  const status = asCleanString(quotation.status);
  const approvalStatus = asCleanString(quotation.approval_status);

  if (status === "Accepted" || approvalStatus === "Approved") {
    return 35;
  }
  if (status === "Sent") {
    return 25;
  }
  if (status === "Draft") {
    return 15;
  }
  return 0;
}

function calculateLeadScore(normalized) {
  const { lead, quotations } = normalized;

  if (FORCED_ZERO_STATUSES.has(lead.status)) {
    return {
      score: 0,
      breakdown: {
        forced_zero: true,
        status: lead.status,
      },
    };
  }

  const contactScore =
    (lead.phone ? 10 : 0) +
    (lead.email ? 5 : 0) +
    (lead.company_name ? 10 : 0) +
    (lead.source ? 10 : 0);

  const statusScore = LEAD_STATUS_WEIGHTS[lead.status] || 0;

  let maxQuotationScore = 0;
  for (const q of quotations) {
    const w = quotationWeight(q);
    if (w > maxQuotationScore) {
      maxQuotationScore = w;
    }
  }

  const rawTotal = contactScore + statusScore + maxQuotationScore;
  const score = Math.min(100, Math.max(0, rawTotal));

  return {
    score,
    breakdown: {
      forced_zero: false,
      contact: contactScore,
      status: statusScore,
      quotation: maxQuotationScore,
    },
  };
}

function classifyScore(score, policy) {
  const p = policy || POLICY_DEFAULTS;
  if (score >= p.hot_threshold) return { tier: "Hot", should_create_task: true, priority: "High", status: "Todo", sla_hours: p.hot_sla_hours };
  if (score >= p.warm_threshold) return { tier: "Warm", should_create_task: true, priority: "Medium", status: "Todo", sla_hours: p.warm_sla_hours };
  return { tier: "Cold", should_create_task: false, priority: null, status: null, sla_hours: null };
}

function extractUserRoles(user) {
  if (!user || typeof user !== "object") {
    return [];
  }
  const roles = Array.isArray(user.roles) ? user.roles.map(asCleanString).filter(Boolean) : [];
  const primaryRole = asCleanString(user.role);
  if (primaryRole && !roles.includes(primaryRole)) {
    roles.push(primaryRole);
  }
  return roles;
}

function selectAssignee(leadOwner, assignmentUsersResponse) {
  const directOwner = asCleanString(leadOwner);
  if (directOwner && !EXCLUDED_ASSIGNEES.has(directOwner)) {
    return directOwner;
  }

  const message =
    assignmentUsersResponse &&
    typeof assignmentUsersResponse === "object" &&
    Array.isArray(assignmentUsersResponse.message)
      ? assignmentUsersResponse.message
      : Array.isArray(assignmentUsersResponse)
        ? assignmentUsersResponse
        : [];

  const usersList = Array.isArray(message[0]) ? message[0] : [];
  const candidates = usersList.filter((u) => {
    if (!u || typeof u !== "object") {
      return false;
    }
    const name = asCleanString(u.name);
    if (!name || EXCLUDED_ASSIGNEES.has(name)) {
      return false;
    }
    if (Object.prototype.hasOwnProperty.call(u, "enabled") && u.enabled === 0) {
      return false;
    }
    return true;
  });

  const salesManager = candidates.find((u) => extractUserRoles(u).includes("Sales Manager"));
  if (salesManager) {
    return asCleanString(salesManager.name);
  }

  const salesUser = candidates.find((u) => extractUserRoles(u).includes("Sales User"));
  if (salesUser) {
    return asCleanString(salesUser.name);
  }

  return "Administrator";
}

function extractLinkedTasks(linkedTasksResponse) {
  if (Array.isArray(linkedTasksResponse)) {
    return linkedTasksResponse;
  }
  const msg = linkedTasksResponse && linkedTasksResponse.message;
  if (!Array.isArray(msg)) {
    return [];
  }
  const slot3 = msg[3];
  if (Array.isArray(slot3)) {
    return slot3;
  }
  if (slot3 && typeof slot3 === "object" && Array.isArray(slot3.tasks)) {
    return slot3.tasks;
  }
  return [];
}

function hasOpenLinkedTask(linkedTasksResponse) {
  const tasks = extractLinkedTasks(linkedTasksResponse);
  return tasks.some((t) => t && OPEN_TASK_STATUSES.has(asCleanString(t.status)));
}

function buildTaskPayload({ lead, score, classification, assignedTo, now }) {
  if (!classification.should_create_task) {
    return null;
  }

  const fullName = [lead.first_name, lead.last_name].filter(Boolean).join(" ").trim() || lead.name || "Lead";
  const dueDate = formatDateTime(addHours(now || new Date(), classification.sla_hours));

  const payload = {
    title: `[${classification.tier} Lead] Follow up with ${fullName}`,
    description: `n8n lead score: ${score} (${classification.tier}). Status: ${lead.status}.`,
    status: classification.status,
    priority: classification.priority,
    due_date: dueDate,
    assigned_to: assignedTo,
  };

  if (lead.name) {
    payload.reference_doctype = "DoubleT Lead";
    payload.reference_docname = lead.name;
  }

  for (const forbidden of FORBIDDEN_TASK_FIELDS) {
    delete payload[forbidden];
  }

  return payload;
}

function evaluateLeadScoring({
  inputPayload,
  assignmentUsersResponse = null,
  linkedTasksResponse = null,
  now = new Date(),
}) {
  const normalized = normalizePayload(inputPayload);
  const { score, breakdown } = calculateLeadScore(normalized);
  const policy = normalizePolicy(inputPayload && inputPayload.policy);
  const classification = classifyScore(score, policy);
  const hasOpenTask = hasOpenLinkedTask(linkedTasksResponse);
  const assignedTo = selectAssignee(normalized.lead.lead_owner, assignmentUsersResponse);

  const shouldCreateTask = classification.should_create_task && !hasOpenTask;
  const taskPayload = shouldCreateTask
    ? buildTaskPayload({
        lead: normalized.lead,
        score,
        classification,
        assignedTo,
        now,
      })
    : null;

  let skipReason = null;
  if (!classification.should_create_task) {
    skipReason = "cold_tier";
  } else if (hasOpenTask) {
    skipReason = "open_task_exists";
  }

  return {
    lead_name: normalized.lead.name,
    score,
    tier: classification.tier,
    breakdown,
    assigned_to: assignedTo,
    has_open_task: hasOpenTask,
    should_create_task: shouldCreateTask,
    skip_reason: skipReason,
    task_payload: taskPayload,
    policy,
    ...buildTelegramAlert({
      policy,
      tier: classification.tier,
      leadName: normalized.lead.name,
      crmUrl: inputPayload && inputPayload.lead && inputPayload.lead.url,
    }),
  };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    EXCLUDED_ASSIGNEES,
    OPEN_TASK_STATUSES,
    FORBIDDEN_TASK_FIELDS,
    normalizePayload,
    calculateLeadScore,
    POLICY_DEFAULTS,
    normalizePolicy,
    buildTelegramAlert,
    classifyScore,
    selectAssignee,
    extractLinkedTasks,
    hasOpenLinkedTask,
    buildTaskPayload,
    evaluateLeadScoring,
    formatDateTime,
  };
}

// n8n Code Node entrypoint
if (typeof $input !== "undefined") {
  const webhookNode =
    typeof $ === "function" ? $("Webhook").first()?.json : null;
  const rawBody = (webhookNode && (webhookNode.body || webhookNode)) || $input.first()?.json || {};
  const assignmentUsersResponse = $input.first()?.json || null;

  const result = evaluateLeadScoring({
    inputPayload: rawBody,
    assignmentUsersResponse,
    linkedTasksResponse: null,
    now: new Date(),
  });

  return [{ json: result }];
}
