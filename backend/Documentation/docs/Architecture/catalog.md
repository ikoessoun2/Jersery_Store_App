# Catalog and inventory

Guests, customers, and administrators can browse categories, products, sizes, and variants. An active administrator access cookie is required for every catalog write. A write without valid authentication returns 401. An authenticated customer receives 403.

| Collection | Collection methods | Detail methods | Deletion |
| --- | --- | --- | --- |
| `/api/categories/` | GET, POST | GET, PUT, PATCH, DELETE | Soft delete. Any associated product blocks deletion. |
| `/api/products/` | GET, POST | GET, PATCH, DELETE | Soft delete. Public reads also hide its variants. |
| `/api/sizes/` | GET, POST | GET, PUT, PATCH, DELETE | Physical delete. Variant references block deletion. |
| `/api/product-variants/` | GET, POST | GET, PUT, PATCH, DELETE | Physical delete. Inventory references block deletion. |

Detail URLs append the numeric ID and a trailing slash. Lists return JSON arrays by default. Pass page or page_size to receive a page envelope. Lists support search. Products can filter by category, and variants by product or size. An empty active product collection returns 404. PATCH preserves omitted fields.

## Catalog rules

A product belongs to one active category when it is created or reassigned. A variant connects an active product with a size and returns `id`, `product`, `size`, `sku`, and `price`. Price is represented as a decimal string in JSON.

The database allows one variant per product-size pair and one variant per SKU. Duplicate SKU or product-size pairs return 409. Invalid references submitted for variants return 400. Missing or hidden records return 404 on detail operations. A protected deletion returns 409 and leaves both records in place. A successful delete returns 204.

## How writes are handled

All catalog viewsets use the same DRF action and permission pattern. A serializer validates the submitted fields. The resource service enforces rules such as active parent relationships, uniqueness, and protected deletion. Detail writes lock the selected row in a transaction. Category and product relationship checks use row locks to coordinate writes with soft deletion.

## Images and inventory

Images belong to a product and can store alt text. At most one image per product can be primary. Inventory stores one quantity per variant, defaulting to zero, and protects that variant from physical deletion. See [Inventory](inventory.md) for availability and stock adjustments. The router does not mount image endpoints.

See the [Swagger reference](../reference/swagger.html) for request and response schemas.
