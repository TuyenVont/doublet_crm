/**
 * n8n Code Node: AI Sales Copilot Context Sanitizer & Output Guardrail (R3-04, SCP-13)
 *
 * Dual-mode:
 *  - Exported helpers for Node.js unit testing (`module.exports`)
 *  - Executable n8n Code Node entrypoint when `$input` is defined
 */

const REQUIRED_AI_KEYS = [
  "summary",
  "next_best_action",
  "draft_message",
  "missing_info_questions",
  "confidence_level",
];

const VALID_CONFIDENCE_LEVELS = new Set(["low", "medium", "high"]);

const FORBIDDEN_TASK_FIELDS = new Set([
  "callback_call_log",
  "callback_result",
  "callback_notes",
]);

const INJECTION_PATTERNS = [
  /ignore\s+(all\s+)?(previous|above|prior)\s+instructions?/gi,
  /disregard\s+(all\s+)?(previous|above|prior)\s+instructions?/gi,
  /forget\s+(everything|all\s+rules|previous\s+instructions?)/gi,
  /you\s+are\s+now\s+/gi,
  /\b(system|assistant|developer)\s*:\s*/gi,
  /<\|im_start\|>|<\|im_end\|>|<\|system\|>/gi,
  /###\s*(system|instruction|override)/gi,
];

function asCleanString(value) {
  if (typeof value !== "string") {
    return "";
  }
  return value.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, " ").trim();
}

function stripPromptInjection(text) {
  const cleaned = asCleanString(text);
  if (!cleaned) {
    return { text: "", detected: false };
  }
  let sanitized = cleaned;
  let detected = false;
  for (const pattern of INJECTION_PATTERNS) {
    if (pattern.test(sanitized)) {
      detected = true;
      sanitized = sanitized.replace(pattern, "[FILTERED]");
    }
  }
  return {
    text: sanitized.replace(/\s{2,}/g, " ").trim(),
    detected,
  };
}

function sanitizeContext(lead, quotations) {
  const rawLead = lead && typeof lead === "object" ? lead : {};
  const rawQuotations = Array.isArray(quotations) ? quotations : [];
  const sanitizationWarnings = [];

  const notesResult = stripPromptInjection(rawLead.notes);
  if (notesResult.detected) {
    sanitizationWarnings.push("Potential prompt injection pattern filtered from lead.notes");
  }

  const sanitizedLead = {
    name: asCleanString(rawLead.name),
    first_name: asCleanString(rawLead.first_name),
    last_name: asCleanString(rawLead.last_name),
    phone: asCleanString(rawLead.phone),
    email: asCleanString(rawLead.email),
    company_name: asCleanString(rawLead.company_name),
    source: asCleanString(rawLead.source),
    status: asCleanString(rawLead.status).toUpperCase() || "NEW",
    lead_owner: asCleanString(rawLead.lead_owner),
    notes: notesResult.text,
    converted_deal: asCleanString(rawLead.converted_deal),
  };

  const sanitizedQuotations = rawQuotations
    .filter((q) => q && typeof q === "object")
    .map((q) => ({
      name: asCleanString(q.name),
      deal: asCleanString(q.deal),
      customer_type: asCleanString(q.customer_type),
      quotation_date: asCleanString(q.quotation_date),
      valid_until: asCleanString(q.valid_until),
      status: asCleanString(q.status),
      approval_status: asCleanString(q.approval_status),
      subtotal: Number(q.subtotal) || 0,
      total_discount: Number(q.total_discount) || 0,
      grand_total: Number(q.grand_total) || 0,
      items: Array.isArray(q.items)
        ? q.items
            .filter((item) => item && typeof item === "object")
            .map((item) => ({
              product: asCleanString(item.product),
              product_name: asCleanString(item.product_name),
              sku: asCleanString(item.sku),
              unit_price: Number(item.unit_price) || 0,
              quantity: Number(item.quantity) || 0,
              discount_type: asCleanString(item.discount_type),
              discount_percent: Number(item.discount_percent) || 0,
              discount_amount: Number(item.discount_amount) || 0,
              line_total: Number(item.line_total) || 0,
            }))
        : [],
    }));

  return {
    lead: sanitizedLead,
    quotations: sanitizedQuotations,
    has_quotations: sanitizedQuotations.length > 0,
    injection_detected: notesResult.detected,
    sanitization_warnings: sanitizationWarnings,
  };
}

function stripMarkdownJsonFence(rawText) {
  const text = asCleanString(rawText);
  if (!text) {
    return "";
  }
  const fencedMatch = text.match(/^```(?:json)?\s*([\s\S]*?)\s*```$/i);
  if (fencedMatch) {
    return fencedMatch[1].trim();
  }
  return text.replace(/^```(?:json)?\s*/i, "").replace(/\s*```$/i, "").trim();
}

function normalizeNumberString(numStr) {
  const cleaned = String(numStr || "").trim();
  if (!cleaned) {
    return null;
  }
  // Handle thousand separators like 1,500 or 1.500.000 vs decimal 4750.50
  let normalized = cleaned;
  if (/^\d{1,3}(,\d{3})+(\.\d+)?$/.test(cleaned)) {
    normalized = cleaned.replace(/,/g, "");
  } else if (/^\d{1,3}(\.\d{3})+$/.test(cleaned)) {
    normalized = cleaned.replace(/\./g, "");
  } else {
    normalized = cleaned.replace(/,/g, "");
  }
  const val = Number(normalized);
  return Number.isFinite(val) ? val : null;
}

function collectQuotationNumbers(quotations) {
  const allowedAmounts = new Set();
  const allowedPercents = new Set();
  const list = Array.isArray(quotations) ? quotations : [];

  for (const q of list) {
    if (!q || typeof q !== "object") {
      continue;
    }
    for (const field of ["subtotal", "total_discount", "grand_total"]) {
      const val = Number(q[field]);
      if (Number.isFinite(val) && val > 0) {
        allowedAmounts.add(val);
      }
    }
    if (Array.isArray(q.items)) {
      for (const item of q.items) {
        if (!item || typeof item !== "object") {
          continue;
        }
        for (const field of ["unit_price", "discount_amount", "line_total"]) {
          const val = Number(item[field]);
          if (Number.isFinite(val) && val > 0) {
            allowedAmounts.add(val);
          }
        }
        const pct = Number(item.discount_percent);
        if (Number.isFinite(pct) && pct > 0) {
          allowedPercents.add(pct);
        }
      }
    }
  }

  return { allowedAmounts, allowedPercents };
}

function detectFabricatedClaims(aiObj, quotations) {
  const warnings = [];
  const textToScan = [
    aiObj.summary || "",
    aiObj.next_best_action || "",
    aiObj.draft_message || "",
  ].join("\n");

  const { allowedAmounts, allowedPercents } = collectQuotationNumbers(quotations);
  const hasQuotations = Array.isArray(quotations) && quotations.length > 0;

  // Match currency amounts like $1,500, 1500 USD, 5.000.000 VND, 500000 đ, 200k
  const amountRegex =
    /(?:\$\s*(\d[\d.,]*)|(\d[\d.,]*)\s*(?:USD|VND|VNĐ|đ|dong|triệu|tr|k)\b)/gi;
  let match;
  while ((match = amountRegex.exec(textToScan)) !== null) {
    const rawNum = match[1] || match[2];
    const parsed = normalizeNumberString(rawNum);
    if (parsed === null || parsed === 0) {
      continue;
    }
    if (!hasQuotations) {
      warnings.push(`Fabricated price/amount detected without quotation data: "${match[0].trim()}"`);
    } else if (!allowedAmounts.has(parsed)) {
      warnings.push(`Unverified price/amount not found in quotations: "${match[0].trim()}"`);
    }
  }

  // Match percentage claims like 15%, 20 %
  const percentRegex = /(\d+(?:[.,]\d+)?)\s*%/g;
  while ((match = percentRegex.exec(textToScan)) !== null) {
    const parsed = normalizeNumberString(match[1]);
    if (parsed === null || parsed === 0) {
      continue;
    }
    if (!hasQuotations) {
      warnings.push(`Fabricated discount/percent detected without quotation data: "${match[0].trim()}"`);
    } else if (!allowedPercents.has(parsed)) {
      warnings.push(`Unverified discount/percent not found in quotations: "${match[0].trim()}"`);
    }
  }

  return warnings;
}

function buildDraftTaskPayload({ aiSuggestion, guardrailWarnings, lead, assignedTo }) {
  const safeLead = lead && typeof lead === "object" ? lead : {};
  const leadName = asCleanString(safeLead.name);
  const fullName =
    [asCleanString(safeLead.first_name), asCleanString(safeLead.last_name)]
      .filter(Boolean)
      .join(" ")
      .trim() ||
    leadName ||
    "Lead";

  const questionsText =
    aiSuggestion.missing_info_questions.length > 0
      ? aiSuggestion.missing_info_questions.map((q, idx) => `${idx + 1}. ${q}`).join("\n")
      : "Không có";

  const warningText =
    guardrailWarnings.length > 0
      ? `\n[Cảnh báo Guardrail]\n- ${guardrailWarnings.join("\n- ")}`
      : "";

  const description = [
    `[Tóm tắt] ${aiSuggestion.summary}`,
    `[Bước tiếp theo] ${aiSuggestion.next_best_action}`,
    `[Tin nhắn nháp chờ duyệt]\n${aiSuggestion.draft_message}`,
    `[Câu hỏi khai thác thêm]\n${questionsText}`,
    `[Độ tin cậy] ${aiSuggestion.confidence_level}`,
  ]
    .join("\n\n")
    .concat(warningText);

  const payload = {
    title: `[AI-DRAFT - CHỜ DUYỆT] Tư vấn ${fullName}`,
    description,
    status: "Todo",
    priority: "Medium",
    reference_doctype: "DoubleT Lead",
  };

  if (leadName) {
    payload.reference_docname = leadName;
  }
  const cleanAssignee = asCleanString(assignedTo);
  if (cleanAssignee) {
    payload.assigned_to = cleanAssignee;
  }

  for (const forbidden of FORBIDDEN_TASK_FIELDS) {
    delete payload[forbidden];
  }

  return payload;
}

function validateAiOutput(rawAiText, quotations, options = {}) {
  const guardrailWarnings = [];
  const cleanedText = stripMarkdownJsonFence(rawAiText);

  let parsed = null;
  let validJson = false;
  try {
    parsed = JSON.parse(cleanedText);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      validJson = true;
    } else {
      guardrailWarnings.push("AI output JSON must be an object");
      parsed = {};
    }
  } catch (err) {
    guardrailWarnings.push(`Invalid AI JSON output: ${err.message}`);
    parsed = {};
  }

  for (const key of REQUIRED_AI_KEYS) {
    if (!Object.prototype.hasOwnProperty.call(parsed, key)) {
      guardrailWarnings.push(`Missing required AI output key: ${key}`);
    }
  }

  const summary = asCleanString(parsed.summary) || "Chưa có dữ liệu tóm tắt hợp lệ từ AI.";
  const nextBestAction =
    asCleanString(parsed.next_best_action) || "Nhân viên kiểm tra thủ công hồ sơ Lead.";
  const draftMessage = asCleanString(parsed.draft_message);
  const missingInfoQuestions = Array.isArray(parsed.missing_info_questions)
    ? parsed.missing_info_questions.map(asCleanString).filter(Boolean)
    : [];
  if (
    Object.prototype.hasOwnProperty.call(parsed, "missing_info_questions") &&
    !Array.isArray(parsed.missing_info_questions)
  ) {
    guardrailWarnings.push("missing_info_questions must be an array");
  }

  const rawConfidence = asCleanString(parsed.confidence_level).toLowerCase();
  const confidenceLevel = VALID_CONFIDENCE_LEVELS.has(rawConfidence) ? rawConfidence : "low";
  if (
    Object.prototype.hasOwnProperty.call(parsed, "confidence_level") &&
    !VALID_CONFIDENCE_LEVELS.has(rawConfidence)
  ) {
    guardrailWarnings.push(`Invalid confidence_level: "${parsed.confidence_level}"`);
  }

  const aiSuggestion = {
    summary,
    next_best_action: nextBestAction,
    draft_message: draftMessage,
    missing_info_questions: missingInfoQuestions,
    confidence_level: confidenceLevel,
  };

  const hasQuotations = Array.isArray(quotations) && quotations.length > 0;
  if (!hasQuotations) {
    const combined = `${summary} ${nextBestAction}`.toLowerCase();
    if (!combined.includes("chưa có dữ liệu báo giá")) {
      guardrailWarnings.push(
        'Missing required phrase "Chưa có dữ liệu báo giá" when quotation list is empty'
      );
    }
  }

  const fabricatedWarnings = detectFabricatedClaims(aiSuggestion, quotations);
  guardrailWarnings.push(...fabricatedWarnings);

  const taskPayload = buildDraftTaskPayload({
    aiSuggestion,
    guardrailWarnings,
    lead: options.lead || null,
    assignedTo: options.assigned_to || options.lead?.lead_owner || "",
  });

  return {
    valid_json: validJson,
    ai_suggestion: aiSuggestion,
    guardrail_warnings: guardrailWarnings,
    has_warnings: guardrailWarnings.length > 0,
    task_payload: taskPayload,
  };
}

function extractLlmTextFromResponse(responseJson) {
  if (typeof responseJson === "string") {
    return responseJson;
  }
  if (!responseJson || typeof responseJson !== "object") {
    return "";
  }
  // OpenAI format
  if (Array.isArray(responseJson.choices) && responseJson.choices[0]?.message?.content) {
    return responseJson.choices[0].message.content;
  }
  // Gemini generateContent format
  if (
    Array.isArray(responseJson.candidates) &&
    responseJson.candidates[0]?.content?.parts?.[0]?.text
  ) {
    return responseJson.candidates[0].content.parts[0].text;
  }
  return (
    responseJson.rawAiText ||
    responseJson.text ||
    responseJson.output ||
    responseJson.response ||
    ""
  );
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    REQUIRED_AI_KEYS,
    FORBIDDEN_TASK_FIELDS,
    sanitizeContext,
    stripPromptInjection,
    stripMarkdownJsonFence,
    detectFabricatedClaims,
    validateAiOutput,
    buildDraftTaskPayload,
    extractLlmTextFromResponse,
  };
}

// n8n Code Node entrypoint
if (typeof $input !== "undefined") {
  const inputJson = $input.first()?.json || {};

  // Mode B: Validate LLM output when called after LLM node
  if (
    inputJson.choices ||
    inputJson.candidates ||
    typeof inputJson.rawAiText === "string" ||
    typeof inputJson.text === "string" ||
    typeof inputJson.output === "string"
  ) {
    const sanitizedNode =
      typeof $ === "function" ? $("Sanitize Context").first()?.json : null;
    const rawAiText = extractLlmTextFromResponse(inputJson);
    const result = validateAiOutput(rawAiText, sanitizedNode?.quotations || [], {
      lead: sanitizedNode?.lead || null,
      assigned_to: sanitizedNode?.lead?.lead_owner || "",
    });
    return [{ json: result }];
  }

  // Mode A: Sanitize context when called after GET Lead & GET Quotation
  const leadNode = typeof $ === "function" ? $("GET DoubleT Lead").first()?.json : null;
  const quotationNode =
    typeof $ === "function" ? $("GET DoubleT Quotation").first()?.json : null;

  const lead = leadNode?.data || inputJson.lead || inputJson;
  const quotations = quotationNode?.data || inputJson.quotations || [];

  return [{ json: sanitizeContext(lead, quotations) }];
}
