# Catalog and inventory

| Record | How it relates to the catalog |
| --- | --- |
| Category | Groups products. The category name is unique. |
| Product | Belongs to one category and stores a name and description. |
| Size | A reusable size label with a unique name. |
| Variant | Associates one product with one size. The database permits one variant per pair and a unique SKU per variant. The variant stores a decimal price. |
| Product image | Belongs to a product and holds an uploaded file reference, alt text, and primary-image flag. A database constraint permits at most one primary image per product. |
| Inventory | Tracks quantity for a variant through a one-to-one relation. The quantity defaults to zero. An inventory record protects its variant from deletion. |

## Browsing and writes

Category, product, size, and variant viewsets are mounted at `/api/` and use `AllowAny` today. Their list actions return JSON arrays. The account-management collections use pagination separately.

Category and product deletion set a flag. Normal category and product lookups exclude flagged records. The category delete service refuses deletion when products reference it. When the product list has no active products, it returns 404.

## Current API limitations

- Size DELETE reaches a view whose service call has no matching method. Use size creation and updates through the mounted endpoints.
- The variant serializer declares image fields. Variant reads with stored records can fail during serialization, and variant create and replace expect fields the serializer does not provide. The database model still stores SKU, size, and price.
- Product image code and the inventory model are present. The router does not mount image or inventory endpoints.

See the [Swagger reference](../reference/swagger.html) for mounted methods and their payloads.
