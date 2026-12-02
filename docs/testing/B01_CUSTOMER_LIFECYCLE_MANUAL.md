# B01 Customer Lifecycle — Manual Browser Verification

Status: **Browser E2E = NOT RUN — pending manual verification**.

Use the approved QA site after `bench migrate` and the production frontend build. Hard-refresh before starting. Use unique email, phone and Company names so the expected duplicate checks are unambiguous. Record the site, browser, role/user, fixture IDs and actual result for every case; do not use real customer data.

## Roles

- Sales User A: owns the test Lead and created destinations.
- Sales User B: same role, different owner; must not see A's records unless shared.
- Sales Manager: can read and convert CRM records in management scope.
- Administrator: only for preparing MOCK inbound fixtures when required.

## Personal customer

1. As Sales User A, create a Personal Lead with unique email/phone and owner A.
2. Open the Lead, choose **Convert Lead**, leave Company as none, turn **Deal** off and convert.
3. Expect one Contact, no Company, no Deal; Lead shows **Open Contact** only.
4. Reload the Lead and Contact. Expect `converted_contact` and customer identity to remain unchanged.
5. Return to the Lead and confirm conversion cannot be run again and no second Contact was created.

## Company customer

1. As Sales User A, create a Company Lead with a unique Company name.
2. Convert with **Create Company**, **Create Deal** on, a readable Deal Stage and amount.
3. Expect one Company, one representative Contact linked to that Company and one Deal whose Contact/Company/source Lead are correct.
4. Reload the Lead, then open Contact, Company and Deal from their separate buttons. Expect every route and relationship to remain correct.

## Existing identity and rollback

1. Create an existing Contact with the same exact email or phone as a fresh Lead. Attempt **Create new Contact**. Expect a generic duplicate warning, no restricted record ID and no partial destination. Select the readable existing Contact explicitly and retry.
2. Create an existing Company with the exact proposed name. Attempt **Create Company**. Expect a duplicate warning and no partial Contact/Deal; select the existing Company explicitly.
3. Select a Contact already linked to another Company. Expect conversion to fail, Lead to remain unconverted and no new Company/Deal.
4. Remove destination create permission in a disposable role fixture or use a role without it. Expect backend denial and zero partial records.

## Role scope

1. As Sales User A, confirm own Lead/Contact/Company/Deal appear in lists and open normally.
2. As Sales User B, search and open A's exact URLs. Expect no list row, label, preview or detail access.
3. Share one record with B and verify only the granted read/write level works.
4. As Sales Manager, open and convert a readable Lead. Expect success. As Guest or an unrelated role, expect denial.

## Conversation continuity and navigation

1. As Administrator, create a Zalo MOCK inbound with a unique external identity; record Conversation, Message and automatic Lead IDs.
2. Convert that Lead as Personal, then repeat with a separate Company fixture.
3. From Inbox use the linked customer route; from Lead use converted Contact/Company/Deal routes; return to Inbox.
4. Reload every page. Expect the same Conversation and Message records, no copied Message, no second Lead/Contact and the original Lead/source provenance retained.
5. Retry the same inbound event. Expect duplicate handling and unchanged customer links.

## Lead page regression

Open the converted Lead and its communication/activity sections. Expect no console error containing `Cannot destructure property 'user'` and no failure attributed to the `ZaloRecordChat` route/chunk. Record any HTTP 4xx/5xx with endpoint and role as a separate blocker.

## Focused retest — manual findings UI-01–UI-07

These cases are **NOT RUN after the fix**. Retest only on the reviewed B01 build and record actual evidence; do not infer PASS from the automated checks.

1. **UI-01 — converted status:** open a converted Lead → Data. Expect `CONVERTED` to be visible and disabled. Try any alternate update path available to the role; expect the backend to reject moving the Lead out of the converted state.
2. **UI-02 — multiple source Leads:** convert two readable Leads into the same existing Contact. Open Contact → Related. Expect both Source Leads. As a user who can read the Contact but only one Lead, expect only that Lead and no label/ID for the restricted Lead.
3. **UI-03 — Deal suggestion:** prepare two Leads for different Contacts in the same Company and open Convert Lead. Expect distinct editable suggestions containing Company + Contact name. Change the title manually and convert; expect the custom title to persist and no uniqueness requirement.
4. **UI-04 — record errors:** as an unrelated Sales User, open exact Lead, Contact, Company and Deal URLs. Expect the same `Access denied` state, plain text only and **Back to list**, with no Retry. For a simulated transient/load failure, expect **Retry** plus **Back to list**.
5. **UI-05 — Contact entry tab:** open a Contact from its list or a non-Zalo CRM route; expect Activity. Open the Contact from Inbox customer details or with an explicit `#zalo oa`/Zalo tab query; expect Zalo OA.
6. **UI-06 — one-click Accept:** assign a Waiting conversation to Sales User A. In Inbox and in a linked record's Zalo OA tab, click Accept once. Expect no Reason dialog, status `In Progress`, and one Accepted handling event with A and the acceptance time.
7. **UI-07 — shared actions and permissions:** on Lead, Contact, Company and Deal Zalo OA tabs, verify Transfer, Resolve and Handling history match Inbox for the same conversation. Transfer from A to B with the required handover reason; expect A to lose conversation/customer access and B to gain it. Resolve as an allowed user; expect the history to show Assigned/Accepted/Transferred/Resolved once each without leaking restricted customer links.

## Result template

| Case | Site / role | Fixture IDs | Result | Notes |
| --- | --- | --- | --- | --- |
| Personal |  |  | PASS/FAIL |  |
| Company |  |  | PASS/FAIL |  |
| Duplicate/rollback |  |  | PASS/FAIL |  |
| Role scope |  |  | PASS/FAIL |  |
| Conversation/retry |  |  | PASS/FAIL |  |
| Lead console regression |  |  | PASS/FAIL |  |
| UI-01 converted status |  |  | PASS/FAIL |  |
| UI-02 multiple source Leads |  |  | PASS/FAIL |  |
| UI-03 Deal suggestion |  |  | PASS/FAIL |  |
| UI-04 access/load errors |  |  | PASS/FAIL |  |
| UI-05 Contact tab context |  |  | PASS/FAIL |  |
| UI-06 one-click Accept |  |  | PASS/FAIL |  |
| UI-07 record conversation actions |  |  | PASS/FAIL |  |
