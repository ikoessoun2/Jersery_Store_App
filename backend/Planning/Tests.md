# Backend tests

Verified on 2026-12-03 with `python manage.py test --noinput` from `backend/`. All 161 tests passed.

## apps.orders.test_storefront.StorefrontApiTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_order_history_lists_only_owned_non_cart_orders` | Paginate and filter the customer's own checkout orders. | ✅ |
| `test_product_photos_are_uploaded_by_staff_and_visible_on_public_product` | Require administrator access to upload photos and expose a gallery and main photo to shoppers. | ✅ |
| `test_public_registration_creates_unverified_customer_and_queues_email` | Enforce CSRF, create a customer without staff privileges, and send verification after commit. | ✅ |

## apps.backoffice.tests.BackofficeTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_account_search_respects_the_selected_role` | Name search is paginated and cannot return an account from another role. | ✅ |
| `test_backoffice_routes_require_administrator_role` | Guests receive 401 and customers receive 403 on every operational collection. | ✅ |
| `test_catalog_keeps_raw_lists_and_supports_search_and_pages` | Existing readers receive arrays while administrative searches can request pages. | ✅ |
| `test_dashboard_metrics_use_confirmed_amounts_and_live_availability` | Only approved payments and unexpired holds affect their respective KPIs. | ✅ |
| `test_operational_filters_apply_before_pagination` | Restrict dashboards to the selected status before counting and paging. | ✅ |
| `test_operational_lists_search_and_exclude_carts` | Stock search includes live holds, orders exclude carts, and payments support outcome search. | ✅ |

## apps.catalog.tests.CatalogAcceptanceTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_W4_01_category_delete_hides_soft_deleted_row` | W4-01. Preserve an unused category row while excluding it from anonymous reads. | ✅ |
| `test_W4_01_category_delete_preserves_referenced_category` | W4-01. Reject deletion of a category with products and retain the relationship. | ✅ |
| `test_W4_01_category_patch_preserves_omitted_fields` | W4-01. Patch a name without clearing the omitted category description. | ✅ |
| `test_W4_02_product_delete_hides_soft_deleted_row` | W4-02. Preserve the deleted product in storage and omit it from public reads. | ✅ |
| `test_W4_02_product_patch_preserves_omitted_fields` | W4-02. Patch a product name while preserving its category and description. | ✅ |
| `test_W4_03_delete_unused_size` | W4-03. An administrator can remove an unused size with HTTP 204. | ✅ |
| `test_W4_03_referenced_size_returns_conflict` | W4-03. A variant reference prevents deletion and leaves both records intact. | ✅ |
| `test_W4_04_create_variant_with_catalog_fields` | W4-04. Create a variant with the submitted product, size, SKU and price. | ✅ |
| `test_W4_04_delete_unreferenced_variant` | W4-04. An administrator can remove a variant without inventory. | ✅ |
| `test_W4_04_inventory_protects_variant` | W4-04. An inventory reference causes 409 and preserves stock and variant rows. | ✅ |
| `test_W4_04_missing_variant_returns_404` | W4-04. Unknown variant IDs return 404 for detail, update, and delete requests. | ✅ |
| `test_W4_04_patch_variant_preserves_omitted_fields` | W4-04. PATCH updates the price independently of the SKU and relationships. | ✅ |
| `test_W4_04_read_variant_fields` | W4-04. List and retrieve the stored variant using its catalog fields. | ✅ |
| `test_W4_04_replace_variant` | W4-04. PUT persists and returns all replacement variant fields. | ✅ |
| `test_W4_05_variant_creation_rejects_bad_references_and_duplicates` | W4-05. Reject bad references with 400 and uniqueness conflicts with 409. | ✅ |
| `test_W4_05_variant_update_rejects_bad_references_and_duplicates` | W4-05. Rejected PATCH requests preserve the whole original variant. | ✅ |
| `test_W4_06_all_roles_see_same_public_lists_and_details` | W4-06. All three roles can browse each resource and receive the same public data. | ✅ |
| `test_W4_06_variants_of_deleted_products_are_hidden` | W4-06. A soft-deleted product's variant is absent from public list and detail. | ✅ |

## apps.catalog.tests.CatalogWritePermissionTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_W3_04_administrator_can_write_catalog` | W3-04. Administrator mutations return success and persist a catalog change. | ✅ |
| `test_W3_04_customer_cannot_write_catalog` | W3-04. Authenticated customer mutations return 403 without changing catalog data. | ✅ |
| `test_W3_04_guest_cannot_write_catalog` | W3-04. Anonymous catalog mutations return 401 and leave the catalog unchanged. | ✅ |

## apps.catalog.tests.CategoryManagementTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_create_category` | Create category | ✅ |
| `test_create_category_with_existing_name` | Create category with existing name | ✅ |
| `test_delete_category` | Delete category | ✅ |
| `test_list_categories` | List categories | ✅ |
| `test_retrieve_category` | Retrieve category | ✅ |
| `test_retrieve_nonexistent_category` | Retrieve nonexistent category | ✅ |
| `test_update_category` | Update category | ✅ |
| `test_update_nonexistent_category` | Update nonexistent category | ✅ |

## apps.catalog.tests.ProductManagementTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_create_product` | Create product | ✅ |
| `test_create_product_with_nonexistent_category` | Create product with nonexistent category | ✅ |
| `test_delete_product` | Delete product | ✅ |
| `test_list_products` | List products | ✅ |
| `test_retrieve_nonexistent_product` | Retrieve nonexistent product | ✅ |
| `test_retrieve_product` | Retrieve product | ✅ |
| `test_update_nonexistent_product` | Update nonexistent product | ✅ |
| `test_update_product` | Update product | ✅ |

## apps.catalog.tests.SizeManagementTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_create_size` | Create size | ✅ |
| `test_create_size_with_duplicate_name` | Create size with duplicate name | ✅ |
| `test_create_size_with_empty_name` | Create size with empty name | ✅ |
| `test_get_all_sizes` | Get all sizes | ✅ |
| `test_get_size_by_id` | Get size by id | ✅ |
| `test_partial_update_size` | Partial update size | ✅ |
| `test_update_size` | Update size | ✅ |

## apps.checkout.tests.CheckoutIntegrationTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_approval_deducts_stock_and_issues_one_receipt_on_retry` | An approved simulation freezes pricing and commits exactly one sale and receipt. | ✅ |
| `test_cart_quantity_and_ownership` | A customer can edit their cart without changing another customer's cart. | ✅ |
| `test_checkout_ownership_and_cancellation` | Another customer cannot read or pay the order. Owner cancellation releases its hold. | ✅ |
| `test_decline_releases_hold_without_deducting_or_issuing_receipt` | A mock decline records the attempt and restores availability. | ✅ |
| `test_disabled_simulator_does_not_start_checkout` | Deployments with mock mode disabled reject checkout before it reserves stock. | ✅ |
| `test_expired_checkout_cannot_pay_or_deduct_stock` | An expired hold is ignored by availability and cannot be settled. | ✅ |
| `test_receipt_failure_rolls_back_all_parts_of_approval` | A failed receipt insert rolls back the payment and stock deduction. | ✅ |
| `test_unavailable_line_rolls_back_entire_checkout` | A shortage on one variant leaves the whole cart editable and creates no holds. | ✅ |

## apps.communication.tests.CommunicationSocketTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_guest_receives_support_reply_and_recovers_history` | Verify a guest-owned socket receives a reply, with durable history after disconnect. | ✅ |
| `test_push_after_commit_and_origin_rejection` | Deliver a real support update and reject an untrusted or invalid handshake. | ✅ |

## apps.communication.tests.CommunicationTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_checkout_records_customer_notifications_once_through_retries` | Notify only the customer when checkout starts and payment settles. | ✅ |
| `test_customer_support_and_notification_ownership` | Expose support replies to their customer without leaking to another account. | ✅ |
| `test_guest_retry_and_reply_with_independent_admin_notifications` | Keep guest history private, notify every admin, and deduplicate retries. | ✅ |
| `test_guest_write_requires_csrf_and_issues_http_only_cookie` | Verify unauthenticated clients still need valid CSRF protection. | ✅ |
| `test_private_chat_reuses_pair_and_excludes_other_administrators` | Allow only the two participants to access a private conversation. | ✅ |
| `test_stock_transition_recovery_and_rollback` | Queue real threshold crossings and discard those from rolled-back checkout. | ✅ |

## apps.home.test_browser_security.BrowserSecurityTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_cors_preflight_allows_credentials_only_for_the_configured_origin` | Permit the CSRF header from the trusted frontend without allowing arbitrary origins. | ✅ |
| `test_login_requires_csrf_and_rotates_the_token` | Reject unprotected sign-in and invalidate the old token after successful login. | ✅ |
| `test_protected_write_needs_both_the_session_and_a_trusted_origin` | Do not let a cross-origin write through even when it has the correct cookies and header. | ✅ |
| `test_refresh_and_logout_require_csrf` | Protect operations that use the refresh cookie without an access token. | ✅ |
| `test_rejected_refresh_expires_both_session_cookies` | Clear stale cookies only after a CSRF-validated request reaches refresh. | ✅ |

## apps.home.tests.AccountSessionAcceptanceTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_W2_01_login_issues_cookies_for_both_roles` | W2-01. Verified administrators and customers both receive session cookies. | ✅ |
| `test_W2_03_reset_request_does_not_disclose_account_existence` | W2-03. Return the same response for known and unknown addresses. | ✅ |
| `test_W2_04_valid_reset_changes_password_for_both_roles` | W2-04. A delivered token replaces the password and rejects the old login. | ✅ |
| `test_W2_05_consumed_token_cannot_replace_password_again` | W2-05. Reuse of a successfully redeemed token returns 400. | ✅ |
| `test_W2_05_expired_token_preserves_password` | W2-05. Simulate time passing after email delivery and reject the expired token. | ✅ |
| `test_W2_05_invalid_replacement_preserves_password` | W2-05. A weak replacement returns 400 and leaves the original hash intact. | ✅ |
| `test_W2_05_invalid_token_preserves_password` | W2-05. An invalid token returns 400 and leaves the original hash intact. | ✅ |
| `test_W2_06_profile_returns_only_the_signed_in_account` | W2-06. Each role can read its own identity without credentials or peer data. | ✅ |

## apps.home.tests.LoginAndCredentialValidationTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_login_with_email_containing_whitespace` | Verify that login succeeds when the email address | ✅ |
| `test_login_with_empty_credentials` | Verify that login fails with HTTP 400 Bad Request | ✅ |
| `test_login_with_inactive_account` | Verify that login fails with HTTP 401 Unauthorized | ✅ |
| `test_login_with_incorrect_password` | Verify that login fails with HTTP 401 Unauthorized | ✅ |
| `test_login_with_nonexistent_email` | Verify that login fails with HTTP 401 Unauthorized | ✅ |
| `test_login_with_unverified_account` | Verify that login fails with HTTP 401 Unauthorized | ✅ |
| `test_login_with_valid_credentials` | Verify that login succeeds with HTTP 200 OK | ✅ |
| `test_login_without_email` | Verify that login fails with HTTP 400 Bad Request | ✅ |
| `test_login_without_password` | Verify that login fails with HTTP 400 Bad Request | ✅ |

## apps.home.tests.TestAccessTokenAuthentication

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_AUTH_021_access_protected_endpoint_without_access_cookie` | Auth 021 access protected endpoint without access cookie | ✅ |
| `test_AUTH_022_access_protected_endpoint_with_invalid_token` | Auth 022 access protected endpoint with invalid token | ✅ |
| `test_AUTH_023_access_protected_endpoint_with_expired_access_token` | Auth 023 access protected endpoint with expired access token | ✅ |
| `test_AUTH_024_access_protected_endpoint_with_malformed_token` | Auth 024 access protected endpoint with malformed token | ✅ |
| `test_AUTH_025_access_protected_endpoint_with_refresh_token_in_access_cookie` | Auth 025 access protected endpoint with refresh token in access cookie | ✅ |
| `test_AUTH_026_access_protected_endpoint_with_tampered_token` | Auth 026 access protected endpoint with tampered token | ✅ |
| `test_AUTH_027_access_protected_endpoint_after_account_deactivation` | Auth 027 access protected endpoint after account deactivation | ✅ |
| `test_protected_endpoint_accepts_valid_access_cookie` | AUTH-020: Access protected endpoint with valid access cookie. | ✅ |

## apps.home.tests.TestLoginAuthenticationSecurity

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_login_cookies_have_configured_expiration_times` | AUTH-015: Cookies have configured expiration times. | ✅ |
| `test_login_cookies_use_configured_samesite_policy` | AUTH-016: Cookies use configured SameSite policy. | ✅ |
| `test_production_login_cookies_are_secure` | AUTH-017: Production cookies use Secure. | ✅ |
| `test_refresh_cookie_has_restricted_path` | AUTH-018: Refresh cookie has restricted path. | ✅ |
| `test_successful_login_does_not_expose_tokens_in_response_body` | AUTH-019: Successful login does not expose JWTs in JSON response. | ✅ |
| `test_successful_login_sets_access_cookie` | AUTH-011: Successful login generates an access token. | ✅ |

## apps.home.tests.TestLogoutAuthentication

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_AUTH_036_logout_with_valid_refresh_cookie` | Auth 036 logout with valid refresh cookie | ✅ |
| `test_AUTH_037_logout_clears_access_cookie` | Auth 037 logout clears access cookie | ✅ |
| `test_AUTH_038_logout_clears_refresh_cookie` | Auth 038 logout clears refresh cookie | ✅ |
| `test_AUTH_039_logout_blacklists_refresh_token` | Auth 039 logout blacklists refresh token | ✅ |
| `test_AUTH_040_reuse_refresh_token_after_logout` | Auth 040 reuse refresh token after logout | ✅ |
| `test_AUTH_041_logout_without_authentication` | Auth 041 logout without authentication | ✅ |

## apps.home.tests.TestRefreshTokenAuthentication

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_AUTH_028_refresh_using_valid_refresh_cookie` | Auth 028 refresh using valid refresh cookie | ✅ |
| `test_AUTH_029_refresh_without_refresh_cookie` | Auth 029 refresh without refresh cookie | ✅ |
| `test_AUTH_030_refresh_using_invalid_refresh_token` | Auth 030 refresh using invalid refresh token | ✅ |
| `test_AUTH_031_refresh_using_expired_refresh_token` | Auth 031 refresh using expired refresh token | ✅ |
| `test_AUTH_032_refresh_using_access_token_instead_of_refresh_token` | Auth 032 refresh using access token instead of refresh token | ✅ |
| `test_AUTH_033_refresh_token_rotation` | Auth 033 refresh token rotation | ✅ |
| `test_AUTH_034_reuse_previously_rotated_refresh_token` | Auth 034 reuse previously rotated refresh token | ✅ |
| `test_AUTH_035_refresh_token_after_account_deactivation` | Auth 035 refresh token after account deactivation | ✅ |

## apps.inventory.tests.InventoryAcceptanceTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_INV_01_missing_and_hidden_variants_return_404` | INV-01. Stock on a deleted product is private, even if units remain. | ✅ |
| `test_INV_01_public_availability_for_missing_zero_and_positive_stock` | INV-01. All roles see the same stock flag, and reads never create inventory. | ✅ |
| `test_INV_02_administrator_reads_exact_counts_and_adjusts_stock` | INV-02. The administrator sees zero before receiving stock, without a read-side insert. | ✅ |
| `test_INV_02_guest_and_customer_cannot_read_exact_stock_or_write` | INV-02. Guests get 401 and customers get 403 without changing stock or audit history. | ✅ |
| `test_INV_03_receipts_and_removals_only_change_the_selected_variant` | INV-03. Initial stock creates one row, and later adjustments can reach zero. | ✅ |
| `test_INV_04_insufficient_stock_rejects_removal` | INV-04. Removing more than the current balance returns 409 with no side effects. | ✅ |
| `test_INV_04_rejects_zero_fractional_and_malformed_deltas` | INV-04. Invalid deltas return 400 without creating a stock position or an audit row. | ✅ |
| `test_INV_05_records_adjustment_actor_reason_time_and_balance` | INV-05. A successful adjustment writes attributable history and the resulting quantity. | ✅ |
| `test_INV_05_stock_change_rolls_back_when_history_write_fails` | INV-05. A failing audit write leaves the original balance intact. | ✅ |
| `test_INV_06_replay_returns_original_result_without_applying_delta_again` | INV-06. Replay returns the original balance even after a later movement. | ✅ |
| `test_INV_06_reused_key_with_different_payload_returns_conflict` | INV-06. A reused key cannot apply a different stock movement. | ✅ |
| `test_INV_07_catalog_delete_cannot_remove_stocked_variant` | INV-07. A catalog delete cannot destroy a variant with an inventory row. | ✅ |

## apps.inventory.tests.InventoryConcurrencyTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_INV_07_concurrent_first_receipts_do_not_lose_updates` | INV-07. Concurrent first receipts produce one stock row with both movements. | ✅ |
| `test_INV_07_concurrent_removals_cannot_take_balance_below_zero` | INV-07. Only one request can remove the last available unit. | ✅ |

## apps.users.tests.AccountPermissionTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_W3_01_guest_cannot_view_own_profile` | W3-01. Own-profile access requires a valid access cookie. | ✅ |
| `test_W3_01_guest_cannot_write_to_account_collections` | W3-01. Anonymous create and PATCH requests return 401 without changing accounts. | ✅ |
| `test_W3_02_customer_cannot_manage_accounts_in_either_collection` | W3-02. Authenticated customers get 403 for every mounted management action. | ✅ |
| `test_W3_03_profile_cannot_be_selected_by_customer_supplied_identifier` | W3-03. A peer identifier cannot replace the account bound to the access cookie. | ✅ |
| `test_W3_05_customer_profile_rejects_privilege_changes` | W3-05. The profile is read-only even when submitted fields request elevated privileges. | ✅ |

## apps.users.tests.AdministratorTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_ADM_001_create_administrator_with_valid_details` | Adm 001 create administrator with valid details | ✅ |
| `test_ADM_002_create_administrator_with_invalid_details` | Adm 002 create administrator with invalid details | ✅ |
| `test_ADM_003_create_administrator_with_missing_details` | Adm 003 create administrator with missing details | ✅ |
| `test_ADM_004_create_administrator_with_existing_email` | Adm 004 create administrator with existing email | ✅ |
| `test_ADM_005_administrator_creation_failure_returns_500` | Adm 005 administrator creation failure returns 500 | ✅ |

## apps.users.tests.EmailVerificationTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_verify_email_from_delivered_link_and_enable_login` | Send one message, confirm its token, and enable login for the intended account. | ✅ |

## apps.users.tests.SeedSuperuserTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_seed_superuser_can_sign_in_to_django_admin` | Create an active staff superuser with a hashed password and admin access. | ✅ |
| `test_seed_superuser_rejects_existing_customer` | Refuse to grant privileges to an existing account using the requested email. | ✅ |
| `test_seed_superuser_rejects_mismatched_passwords` | Leave no account behind when the password confirmation differs. | ✅ |

## apps.users.tests.UserManagementTests

| Test | Verified behavior | Status |
| --- | --- | --- |
| `test_W1_02_administrator_detail_rejects_unknown_and_customer_ids` | W1-02. Require HTTP 404 for missing IDs and IDs belonging to customers. | ✅ |
| `test_W1_02_list_contains_only_administrators` | W1-02. List administrator accounts and require the customer fixture to be absent. | ✅ |
| `test_W1_02_retrieve_administrator` | W1-02. Retrieve a known administrator by ID and verify their returned details. | ✅ |
| `test_W1_03_reject_invalid_or_duplicate_administrator_contact_details` | W1-03. Reject invalid contact fields with 400 and cross-account duplicates with 409. | ✅ |
| `test_W1_03_update_administrator_contact_details` | W1-03. Persist valid administrator contact changes without altering credentials or role. | ✅ |
| `test_W1_04_deactivate_administrator_and_reject_existing_session` | W1-04. Deactivate an administrator who can initially reach the protected route. | ✅ |
| `test_W1_05_create_customer_with_hashed_password` | W1-05. Create a customer with HTTP 201 and verify the persisted contact details and role. | ✅ |
| `test_W1_05_reject_invalid_or_duplicate_customer_creation` | W1-05. Reject duplicate email with 409 and invalid input with 400. | ✅ |
| `test_W1_06_customer_detail_rejects_unknown_and_administrator_ids` | W1-06. Require HTTP 404 for missing IDs and IDs belonging to administrators. | ✅ |
| `test_W1_06_list_contains_only_customers_without_credentials` | W1-06. List only customers and validate their response fields without exposing credentials. | ✅ |
| `test_W1_06_retrieve_customer_without_credentials` | W1-06. Retrieve a known customer by ID and verify that the detail response omits credentials. | ✅ |
| `test_W1_07_deactivate_customer_and_reject_existing_session` | W1-07. Deactivate a customer and verify that access, refresh, and fresh login return 401. | ✅ |
| `test_W1_07_reject_invalid_or_duplicate_customer_contact_details` | W1-07. Reject invalid contact fields with 400 and cross-account duplicates with 409. | ✅ |
| `test_W1_07_update_customer_contact_details` | W1-07. Persist valid customer contact changes without altering credentials or role. | ✅ |
