# Frontend tests

Verified on 2026-12-03 with `npm test` from `frontend/`. All 14 browser tests passed.

## admin.spec.ts

| Browser scenario | Status |
| --- | --- |
| updates the notification bell on a server push | ✅ |
| opens a support notification and replies from the conversation | ✅ |
| starts a private chat by selecting a colleague by name | ✅ |
| signs in, renders backend KPIs, and signs out | ✅ |
| returns to sign-in when refresh is rejected on an open workspace | ✅ |
| searches and paginates categories, and creates a category | ✅ |
| uploads a product photo from the catalog gallery without entering an ID | ✅ |
| retries an uncertain stock movement with the same key | ✅ |
| does not display the dashboard to a customer | ✅ |
| inspects a stored receipt without performing a payment action | ✅ |
| filters orders and uses navigation at a phone viewport | ✅ |
| keeps a protected deletion open and displays the conflict | ✅ |
| guides an empty store to setup and asks for category names, not identifiers | ✅ |
| refreshes a rejected CSRF token before retrying the same sign-in | ✅ |
