# Backend production backlog

This backlog tracks work beyond the implemented backend. A production deployment needs the launch-blocking items validated in its actual environment.

## P0 · Before a public launch

| Area | Work and acceptance check |
| --- | --- |
| Deployment secrets | Supply production secrets through the deployment environment. Rotate any credentials previously committed or reused. Use a least-privilege PostgreSQL account and verify secret values are excluded from logs, images, builds, and backups. |
| HTTP and proxy | Configure the approved hosts, exact origins, TLS, and static/media serving. If TLS terminates at a proxy, configure trusted scheme forwarding and verify direct access cannot spoof it. Test secure cookies and the HTTPS redirect through the actual proxy. |
| Cookie API protection | CSRF protection is implemented for unsafe API requests. Validate the deployed browser origins, proxy HTTPS behavior, and Secure cookie flags before launch. |
| Identity and abuse controls | Rate-limit login, refresh, verification, and reset. Test expiry, replay, wrong-purpose tokens, delivery failure, and generic acknowledgements. Decide session revocation on password reset or account deactivation, and ensure changing an email requires new verification. |
| Staff access | Provision staff separately from customers. Assign least-privilege Django admin permissions. Test unauthorized admin access and establish account recovery and staff-access audits. |
| Provider-backed checkout | Introduce a real provider adapter and authenticated callbacks. Validate amount, currency, order ownership and callback replay. Keep the simulator disabled on deployed settings. Keep refunds and late payment reconciliation explicit. |
| Inventory and checkout safety | Add real concurrent last-unit checkout tests, payment retry and expiry races, stock release/reconciliation, and stock discrepancy alerts. Define how restocks, returns, and authorized adjustments affect balances. |
| Outbound mail | Configure and verify SMTP and the sender domain. Use a transactional outbox or equivalent durable task for receipts and retryable notifications. Track delivery without logging token links. |
| Database release process | Run migrations against a staging clone and rehearse backup, restore, and rollback. Set automated backups and retention. Verify transaction and uniqueness tests against PostgreSQL in CI. |
| Monitoring and reliability | Add readiness/health probes, structured logs with request/order IDs, error reporting, latency and stock/payment failure metrics, alert routing, and a deployment rollback procedure. |
| Release checks | Run the full backend suite, production settings checks, strict OpenAPI validation, MkDocs build, dependency scanning, and post-deploy smoke tests. Confirm demo-only routes cannot create real paid orders in a deployed environment. |

## P1 · Complete the storefront and operational workflows

| Owner | Remaining work |
| --- | --- |
| Storefront integration | Hand off the signup, catalog, cart, and order APIs to the storefront developer. Configure the verification landing page, then validate signup through receipt in the integrated storefront. Decide which docs and API references should be publicly accessible after deployment. |
| Users | Define customer onboarding, address/contact changes, email re-verification, recurring token blacklist cleanup, and account privacy and retention. Test administrator authorization and session behavior after account changes. |
| Catalog | Load launch photos and verify public media delivery in staging. Define storage cleanup and retention for replaced and removed files. |
| Inventory | Add an operator-facing balance/history view or API if needed. Reconcile recorded and physical stock. Define how to retain or clean up expired reservations while preserving movement history. |
| Orders and delivery | Connect order history to the storefront. Define one delivery or pickup workflow in the delivery app, including the status shoppers will see. Decide whether guest checkout, cancellation after payment, tax, and returns are required. |
| Payments | Store provider references and reconcile captures, refunds, duplicate callbacks, and ambiguous provider timeouts. Keep card handling inside the provider's integration. |
| Checkout | Add durable receipt delivery and its retries, observable expiry processing, recovery for late payments, and repeatable end-to-end checkout tests using the provider sandbox. |

## P2 · Scaling and upkeep

- Profile catalog, inventory, and order queries with realistic volume. Add indexes based on measured access patterns.
- Define data retention for customer records, reset/verification logs, payment events, order records, and backups.
- Apply regular dependency updates. Review worker retries, database timeouts, and capacity before load testing.
- Keep Swagger contracts, model diagrams, and operator runbooks in the same change as implementation updates.
