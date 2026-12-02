# About the backend

The backend uses Django, Django REST Framework, PostgreSQL, and Simple JWT. It provides the catalog API, cookie-based session endpoints, and administrator and customer account management. Django serves a compiled frontend from `backend/static/dist/` at the root URL when that build exists.

Use the [route reference](../Architecture/scope.md) to see which endpoints are wired into Django. The [repository map](../Architecture/file_structure.md) shows where the implementation lives.
