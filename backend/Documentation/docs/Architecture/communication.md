# Real-time communication

[Open the admin workspace handbook](/frontend-docs/) · [Open Swagger](/api/docs/swagger/)

The communication app owns the support inbox, private administrator chats, and the notification feed. Django REST Framework saves and reads records. Channels sends change hints to connected clients, and the database preserves unread work while clients are offline.

## Use the API from another client

Use HTTPS in deployment. A browser client should set `credentials: 'include'` for requests and let the browser send cookies on the socket handshake. A native or command-line client must keep a cookie jar and supply its allowed origin on the WebSocket handshake. Prefer hosting the customer frontend on the same site. For a separate browser origin, configure `DJANGO_CORS_ALLOWED_ORIGINS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, and `DJANGO_WEBSOCKET_ORIGINS` with the exact origin. A cross-site browser may block third-party cookies even with the correct server settings.

1. Request `GET /api/csrf/` and retain the cookie. Put its returned `csrf_token` in `X-CSRFToken` on each write.
2. For customers, sign in at `POST /login/` and fetch a fresh CSRF token after sign-in. For guests, call `POST /api/communication/support/` directly to receive the 30-day HttpOnly support cookie. Keep this cookie to reopen the same conversation.
3. Open `wss://<backend-host>/ws/communication/` in production. Use `ws://` for local HTTP. Fetch current conversations and unread counts after the connection opens and whenever it reconnects.
4. Send messages via HTTP. Generate a UUID once per message attempt. Reuse it with the same body if the result was uncertain. A changed body needs a new key.

All paths below are relative to `/api/communication/`.

| Method and path | Access and response |
| --- | --- |
| `POST support/` | Customer or guest. Returns `201` with a conversation on first contact and `200` when reopening it. |
| `GET conversations/?kind=support` | Lists conversations visible to the caller. Administrators can use `kind=direct` for their private chats. |
| `GET conversations/{thread_id}/` | Returns the visible conversation. A missing or inaccessible thread returns `404`. |
| `GET conversations/{thread_id}/messages/` | Newest messages first. The response includes sender name, body, timestamp, and whether the viewer sent each message. |
| `POST conversations/{thread_id}/messages/` | Takes `client_id` (UUID) and `body` (1–4,000 characters). Returns `201` on send, `200` on an identical retry, or `409` when the same key has different text. |
| `GET colleagues/?search=alex` | Active administrators can search for colleagues by name or email. |
| `POST direct/` | Administrator only. Takes a colleague's `recipient` ID from the directory. Returns `201` on creation or `200` for the existing pair. |
| `GET notifications/?unread=true` | Lists the caller's notifications. Omit `unread` to include read entries. |
| `GET notifications/unread/` | Returns `{"count": 3}` for the caller. |
| `POST notifications/{notice_id}/read/` | Sets that recipient's read timestamp once and returns the notification. |

Lists use `count`, `next`, `previous`, and `results`. Send `page` and `page_size` to page through history. Support creation is limited to 30 requests per hour and message sends to 60 per minute, using the account for signed-in users and the client IP for guests. Throttled requests return `429`. The CSRF bootstrap, login, and refresh flows follow [Browser security](browser_security.md).

### WebSocket events

| JSON payload | What to reload |
| --- | --- |
| `{"type":"conversation.changed","conversation_id":"…","message_id":"…"}` | Update the conversation list, refresh that thread if open, and refresh notifications and unread count. |
| `{"type":"notifications.changed"}` | Refresh the notification feed and unread count. |

The socket is receive-only. An unrecognized origin or invalid identity is denied during the handshake. After connection, close code `4401` means the current identity expired or lost access. Refresh over HTTPS where applicable, reconnect with backoff, then reload current data. Close code `4405` follows an attempt to send an application command over the socket.

## Notification rules

| Event | Recipients | Relevant fields in `data` |
| --- | --- | --- |
| `message.received` | Each active administrator for inbound support messages. The customer or guest for support replies. The other administrator for direct chat. | `conversation_id`, `message_id` |
| `checkout.started`, `checkout.cancelled`, `checkout.expired` | Checkout owner when the corresponding transition is recorded. | `order_id`, `state` |
| `payment.approved`, `payment.declined` | Checkout owner after the simulated payment outcome commits. | `order_id`, `state`, `payment_id`, `outcome` |
| `order.paid`, `order.declined` | Order owner after the corresponding terminal transition. | `order_id`, `state` |
| `stock.low`, `stock.out` | Each active administrator when available stock drops into 1–5 or from positive to zero. Recovery permits another alert on a later drop. | `variant_id`, `sku`, `available` |

Checkout currently records expiry when completion detects an expired checkout. Reservation expiry releases available stock by time, and the worker reconciles that stock recovery independently.

## Find the implementation

| Area | Source |
| --- | --- |
| REST permissions, serializers, paths | `apps/communication/views.py`, `serializer.py`, `urls.py` |
| Guest credential, conversation membership, sends and retries | `apps/communication/identity.py`, `service.py` |
| Guest, conversation, message, notification and outbox records | `apps/communication/models.py` |
| Origin checks, cookie authentication and socket events | `backend/asgi.py`, `apps/communication/consumers.py` |
| Inventory threshold evaluation | `apps/inventory/availability_events.py` and `StockAlertState` in Inventory's models |
| Event boundary from inventory and checkout | `backend/domain_events.py`, `apps/communication/subscribers.py` |
| Durable stock events and reservation expiry reconciliation | `apps/communication/management/commands/process_communication.py` |

## Run and deploy

From `backend/` with the environment activated, install `requirements.txt` and run `python manage.py migrate`. Run the ASGI server with `python -m uvicorn backend.asgi:application --host 127.0.0.1 --port 8000 --reload` for development. Django's plain `runserver` in this project serves HTTP only.

Use a shared Redis instance for the ASGI server and stock worker. Set `DJANGO_CHANNEL_REDIS_URL` in both processes. In a second terminal, run `python manage.py process_communication --watch`. It checks committed stock events every two seconds and reconciles availability every minute. Run the command once without `--watch` if an external scheduler manages it. Without local Redis, a single ASGI process delivers its own message and checkout events live, and stock notifications from the separate worker appear on the next HTTP refresh. In production, place the ASGI server behind an HTTPS proxy that forwards WebSocket upgrades and set the exact allowed socket origins. Supervise the worker so it restarts after process or database failures.
