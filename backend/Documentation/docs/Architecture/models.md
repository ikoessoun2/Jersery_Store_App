# Data models and relationships

`UUID order_reference` correlates payments and reservations with orders. Those links are application-managed IDs. The receipt's order link and the remaining relationships below are database foreign keys.

```mermaid
erDiagram
    USER ||--o{ ORDER : owns
    USER ||--o{ INVENTORY_ADJUSTMENT : records
    CATEGORY ||--o{ PRODUCT : contains
    PRODUCT ||--o{ PRODUCT_VARIANT : offers
    SIZE ||--o{ PRODUCT_VARIANT : labels
    PRODUCT ||--o{ PRODUCT_IMAGE : displays
    PRODUCT_VARIANT ||--o| INVENTORY : tracks
    PRODUCT_VARIANT ||--o{ INVENTORY_ADJUSTMENT : changes
    PRODUCT_VARIANT ||--o{ INVENTORY_RESERVATION : holds
    PRODUCT_VARIANT o|--o{ ORDER_LINE : references
    ORDER ||--o{ ORDER_LINE : contains
    ORDER ||--o| RECEIPT : issues
```

| Model | Key fields | Constraints and lifecycle | Maintenance file |
| --- | --- | --- | --- |
| User | Email, phone, role, verified and active flags | Unique email and phone. Application roles are separate from Django staff permissions. | `apps/users/models.py` |
| Category | Name, description, deletion flag | Unique name. The API refuses soft deletion while any products refer to it. | `apps/catalog/models.py` |
| Product | Category, name, description, timestamps, deletion flag | A protected category link. Soft deletion hides the product and its variants from public browsing. | `apps/catalog/models.py` |
| Size | Name | Unique name. Variants protect a size from deletion. | `apps/catalog/models.py` |
| ProductVariant | Product, size, SKU, decimal price | Unique SKU and product-size pair. Stock and history can protect the variant. | `apps/catalog/models.py` |
| ProductImage | Product, image, primary flag, alt text | At most one nominated primary image per product. Public catalog responses include the gallery and an effective primary photo. | `apps/catalog/models.py` |
| Inventory | Variant, on-hand quantity, timestamps | One row per variant with a non-negative quantity. A missing row reads as zero. | `apps/inventory/models.py` |
| InventoryAdjustment | Variant, actor, delta, reason, ending balance, key | Unique UUID key, nonzero delta, non-negative ending balance, and protected links. | `apps/inventory/models.py` |
| InventoryReservation | Order reference, variant, quantity, expiry, state | One hold per order and variant. Positive quantity. State tracks held, released, or consumed. | `apps/inventory/models.py` |
| Order | UUID, customer, state, checkout key, expiry, total, currency | One editable cart per customer. Checkout keys are unique per customer. | `apps/orders/models.py` |
| OrderLine | Order, variant, SKU, name, quantity, unit price | One line per order and variant, with a positive quantity. If a variant is removed, captured fields remain. | `apps/orders/models.py` |
| Payment | UUID, order reference, amount, currency, outcome | One local simulation result per order reference. | `apps/payments/models.py` |
| Receipt | UUID, order, payment reference, amount, currency, issued time | One per order and payment reference. Line details come from the frozen order. | `apps/orders/models.py` |

Django and Simple JWT also manage sessions, permissions, and refresh-token blacklist records. Use migrations next to each app's models when changing persistence.
