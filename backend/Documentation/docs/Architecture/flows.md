# Request and state flows

## Request path

```mermaid
flowchart LR
    A["HTTP request"] --> B["Project and app URL patterns"]
    B --> C["Authentication and permissions"]
    C --> D["DRF serializer"]
    D --> E["View or application service"]
    E --> F["PostgreSQL"]
    F --> G["Response serializer and status"]
    C -->|"Missing or denied"| H["401 or 403"]
    D -->|"Bad input"| I["400 with field errors"]
    E -->|"Missing or conflicting record"| J["404 or 409"]
```

## Sign-in and account recovery

```mermaid
sequenceDiagram
    participant Browser
    participant Users
    participant Mail as Django mail backend
    participant Auth as Session API
    Browser->>Users: Request verification or password recovery
    Users->>Mail: Send purpose-specific token if eligible
    Users-->>Browser: 202 acknowledgement
    Browser->>Users: POST uid and token from email
    Users-->>Browser: 200 confirmed or 400 rejected
    Browser->>Auth: POST email and password
    Auth-->>Browser: 200 and HttpOnly cookies
    Browser->>Auth: POST refresh or logout with refresh cookie
    Auth-->>Browser: Rotate or expire cookies
```

Mail submission occurs during the current HTTP request. The same configured backend handles both account messages.

## Checkout states

```mermaid
stateDiagram-v2
    [*] --> Cart
    Cart --> Pending: Freeze prices and reserve stock
    Pending --> Paid: Approve mock payment and issue receipt
    Pending --> Declined: Record decline and release stock
    Pending --> Cancelled: Owner cancels and releases stock
    Pending --> Expired: Completion attempted after the hold expires
```

```mermaid
sequenceDiagram
    participant Client
    participant Checkout
    participant Orders
    participant Inventory
    participant Payments
    Client->>Checkout: Start with idempotency key
    Checkout->>Inventory: Reserve all variants for the order
    Checkout->>Orders: Freeze lines and mark pending
    Checkout-->>Client: 201 or 200 replay
    Client->>Checkout: Complete with approved outcome
    Checkout->>Inventory: Consume the hold
    Checkout->>Payments: Record simulated result
    Checkout->>Orders: Mark paid and issue receipt
    Checkout-->>Client: 200 with terminal order
```

Stock, payment, order state, and receipt commit together on approval. For code ownership, see [where to make changes](code_map.md).