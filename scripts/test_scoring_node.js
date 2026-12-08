#!/usr/bin/env node
"use strict";

const assert = require("node:assert/strict");
const {
  FORBIDDEN_TASK_FIELDS,
  evaluateLeadScoring,
  selectAssignee,
} = require("../n8n/scoring_code_node.js");

const FIXED_NOW = new Date(2026, 11, 7, 10, 0, 0); // 2026-12-07 10:00:00 local

function runTest(name, fn) {
  try {
    fn();
    console.log(`PASS: ${name}`);
  } catch (err) {
    console.error(`FAIL: ${name}`);
    console.error(err);
    process.exitCode = 1;
  }
}

// Case 1: Hot (70-100)
runTest("Case 1 - Hot lead (score >= 70) creates High priority Todo task with SLA +4h", () => {
  const res = evaluateLeadScoring({
    now: FIXED_NOW,
    inputPayload: {
      event: "lead.scoring.requested",
      lead: {
        name: "LEAD-HOT-01",
        first_name: "Minh",
        last_name: "Nguyen",
        phone: "+84901234567", // +10
        email: "minh@example.com", // +5
        company_name: "Acme VN", // +10
        source: "Website", // +10
        status: "QUALIFIED", // +25 => 60
        lead_owner: "sales1@example.com",
      },
      quotations: [
        { name: "QUO-00001", status: "Draft", approval_status: "Not Required" }, // +15
        { name: "QUO-00002", status: "Sent", approval_status: "Approved" }, // +35 (max) => 95
      ],
    },
  });

  assert.equal(res.score, 95);
  assert.equal(res.tier, "Hot");
  assert.equal(res.should_create_task, true);
  assert.equal(res.assigned_to, "sales1@example.com");
  assert.ok(res.task_payload);
  assert.equal(res.task_payload.status, "Todo");
  assert.equal(res.task_payload.priority, "High");
  assert.equal(res.task_payload.due_date, "2026-12-07 14:00:00");
  assert.match(res.task_payload.due_date, /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/);
  assert.equal(res.task_payload.reference_doctype, "DoubleT Lead");
  assert.equal(res.task_payload.reference_docname, "LEAD-HOT-01");
  for (const field of FORBIDDEN_TASK_FIELDS) {
    assert.equal(Object.prototype.hasOwnProperty.call(res.task_payload, field), false);
  }
});

// Case 2: Warm (40-69)
runTest("Case 2 - Warm lead (score 40-69) creates Medium priority Todo task with SLA +24h", () => {
  const res = evaluateLeadScoring({
    now: FIXED_NOW,
    inputPayload: {
      lead: {
        name: "LEAD-WARM-01",
        first_name: "Lan",
        last_name: "Tran",
        phone: "+84909998888", // +10
        email: "lan@example.com", // +5
        company_name: "", // +0
        source: "Facebook", // +10
        status: "CONTACTED", // +15 => 40
        lead_owner: "sales2@example.com",
      },
      quotations: [{ name: "QUO-00010", status: "Draft", approval_status: "Not Required" }], // +15 => 55
    },
  });

  assert.equal(res.score, 55);
  assert.equal(res.tier, "Warm");
  assert.equal(res.should_create_task, true);
  assert.ok(res.task_payload);
  assert.equal(res.task_payload.status, "Todo");
  assert.equal(res.task_payload.priority, "Medium");
  assert.equal(res.task_payload.due_date, "2026-12-08 10:00:00");
});

// Case 3: Cold (0-39)
runTest("Case 3 - Cold lead (score 0-39) does not create task", () => {
  const res = evaluateLeadScoring({
    now: FIXED_NOW,
    inputPayload: {
      lead: {
        name: "LEAD-COLD-01",
        first_name: "An",
        phone: "+84901112222", // +10
        email: "", // +0
        company_name: "", // +0
        source: "", // +0
        status: "NEW", // +5 => 15
      },
      quotations: [],
    },
  });

  assert.equal(res.score, 15);
  assert.equal(res.tier, "Cold");
  assert.equal(res.should_create_task, false);
  assert.equal(res.skip_reason, "cold_tier");
  assert.equal(res.task_payload, null);
});

// Case 4: UNQUALIFIED / JUNK forced to 0
runTest("Case 4 - UNQUALIFIED and JUNK force total score to 0 regardless of other signals", () => {
  for (const forcedStatus of ["UNQUALIFIED", "JUNK"]) {
    const res = evaluateLeadScoring({
      now: FIXED_NOW,
      inputPayload: {
        lead: {
          name: `LEAD-${forcedStatus}`,
          first_name: "Test",
          phone: "+84901234567",
          email: "test@example.com",
          company_name: "Big Corp",
          source: "Referral",
          status: forcedStatus,
          lead_owner: "sales1@example.com",
        },
        quotations: [
          { name: "QUO-00099", status: "Accepted", approval_status: "Approved" },
        ],
      },
    });

    assert.equal(res.score, 0);
    assert.equal(res.tier, "Cold");
    assert.equal(res.should_create_task, false);
    assert.equal(res.task_payload, null);
  }
});

// Case 5: lead_owner=null, last_name=null, fallback message[0]
runTest("Case 5 - Null-safe normalization and fallback assigned_to from message[0]", () => {
  const assignmentUsersResponse = {
    message: [
      [
        { name: "woo-integration@example.com", roles: ["Sales Manager", "WooCommerce Integration"], enabled: 1 },
        { name: "user1@example.com", roles: ["Sales User"], enabled: 1 },
        { name: "manager1@example.com", roles: ["Sales Manager"], enabled: 1 },
      ],
      [],
    ],
  };

  const res = evaluateLeadScoring({
    now: FIXED_NOW,
    assignmentUsersResponse,
    inputPayload: {
      lead: {
        name: "LEAD-NULL-01",
        first_name: "Huy",
        last_name: null,
        phone: "+84905556666", // +10
        email: null, // +0
        company_name: "NullSafe Co", // +10
        source: "Direct", // +10
        status: "CONVERTED", // +30 => 60 (Warm)
        lead_owner: null,
      },
      quotations: null,
    },
  });

  assert.equal(res.score, 60);
  assert.equal(res.tier, "Warm");
  assert.equal(res.assigned_to, "manager1@example.com");
  assert.equal(res.task_payload.title, "[Warm Lead] Follow up with Huy");
  assert.equal(res.task_payload.assigned_to, "manager1@example.com");

  // Verify Sales User fallback when no Sales Manager exists (and woo-integration is still excluded)
  const salesUserOnly = selectAssignee(null, {
    message: [
      [
        { name: "woo-integration@example.com", roles: ["Sales Manager"], enabled: 1 },
        { name: "user2@example.com", roles: ["Sales User"], enabled: 1 },
      ],
    ],
  });
  assert.equal(salesUserOnly, "user2@example.com");

  // Verify Administrator fallback when list is empty
  const adminFallback = selectAssignee("", { message: [[], []] });
  assert.equal(adminFallback, "Administrator");
});

// Case 6: Duplicate task prevention via get_linked_tasks
runTest("Case 6 - Duplicate task prevention skips when open task exists (Backlog/Todo/In Progress)", () => {
  for (const openStatus of ["Backlog", "Todo", "In Progress"]) {
    const res = evaluateLeadScoring({
      now: FIXED_NOW,
      inputPayload: {
        lead: {
          name: "LEAD-DUP-01",
          first_name: "Tuan",
          phone: "+84907778888",
          email: "tuan@example.com",
          company_name: "Dup Co",
          source: "Website",
          status: "QUALIFIED",
          lead_owner: "sales1@example.com",
        },
        quotations: [{ name: "QUO-00050", status: "Sent" }],
      },
      linkedTasksResponse: {
        message: [[], [], [], [{ name: "TASK-001", status: openStatus }], []],
      },
    });

    assert.equal(res.tier, "Hot");
    assert.equal(res.has_open_task, true);
    assert.equal(res.should_create_task, false);
    assert.equal(res.skip_reason, "open_task_exists");
    assert.equal(res.task_payload, null);
  }

  // Done / Canceled tasks should NOT block creation
  const resClosedOnly = evaluateLeadScoring({
    now: FIXED_NOW,
    inputPayload: {
      lead: {
        name: "LEAD-DUP-02",
        first_name: "Tuan",
        phone: "+84907778888",
        email: "tuan@example.com",
        company_name: "Dup Co",
        source: "Website",
        status: "QUALIFIED",
        lead_owner: "sales1@example.com",
      },
      quotations: [{ name: "QUO-00051", status: "Sent" }],
    },
    linkedTasksResponse: {
      message: [
        [],
        [],
        [],
        [
          { name: "TASK-002", status: "Done" },
          { name: "TASK-003", status: "Canceled" },
        ],
        [],
      ],
    },
  });

  assert.equal(resClosedOnly.has_open_task, false);
  assert.equal(resClosedOnly.should_create_task, true);
  assert.ok(resClosedOnly.task_payload);
});

if (process.exitCode && process.exitCode !== 0) {
  process.exit(process.exitCode);
}
console.log("ALL 6 SCORING CONTRACT TESTS PASSED.");
