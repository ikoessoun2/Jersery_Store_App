# Django admin

Open `/admin/` with a Django staff account. The admin uses Django sessions and a staff permission check. The application administrator role governs the JSON APIs. The seed command grants both roles.


## Seed the first administrator

From `backend/` in the activated virtual environment, apply migrations and run the seed command with your own identity details.

```powershell
python manage.py migrate
python manage.py seed_superuser --email admin@example.test --first-name Store --last-name Admin --phone-number "+233241234567"
```

Enter your password twice when prompted. The terminal does not echo it. The command creates an active Django superuser with the application administrator role. Sign in with your email and password at `/admin/`.

Running the command again for the same active superuser leaves the account and password intact. If the email is already assigned to another account, the command refuses to promote it. The seeded email still follows the normal verification flow before API login.

| Section | What to inspect |
| --- | --- |
| Users | Contact details, role, verification, activation, and staff flags. Superusers can create and change accounts. |
| Catalog | Categories, products, sizes, variants, and image metadata. |
| Inventory | On-hand balances, adjustment history, and checkout reservations. |
| Orders | Customer carts, order state, line items, and receipts. |
| Payments | Simulated outcomes searchable by payment or order UUID. |

Catalog, inventory, payments, and orders are view-only in the admin. Use the corresponding APIs for writes that need transactions or validation. User editing uses Django's password-aware forms. See the [code map](../Architecture/code_map.md) for the admin file locations.