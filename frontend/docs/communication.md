# Messages and notifications

| Task | Steps |
| --- | --- |
| Reply to a shopper | Open **Messages → Support inbox**, select a conversation, and type a reply. All administrators can see replies in the support inbox. |
| Message a colleague | Use **New private chat** and search by name. Select the colleague to open the conversation. Only the two participants can read it. |
| Review a new message | Open the bell and choose **Open conversation**. Opening a notification marks it read for your account. |
| Investigate a stock alert | Choose **View stock** to open Inventory filtered to the affected stock code. The available quantity is the on-hand count minus active holds. |
| Clear an alert without opening it | Choose **Mark as read**. Use **Unread only** to see what still needs attention. |

The bell and open conversations update when a live connection is available. If the connection drops, the workspace reconnects and checks for missed updates. A failed message keeps your draft so you can retry.

## Find the code

| Change | Source |
| --- | --- |
| Inbox, private chat picker, conversation history or notification list | `src/features/communication/CommunicationPages.tsx` |
| Unread badge or socket reconnect behavior | `src/features/communication/live.tsx` |
| Common cookie, CSRF and token refresh handling | `src/api/api.ts` |
| Browser acceptance tests | `tests/admin.spec.ts` |

[API and deployment reference](/official-docs/Architecture/communication/)
