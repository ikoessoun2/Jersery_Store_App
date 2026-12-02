# Authentication tests

`apps.home.tests` contains 37 API tests across five classes. Run this module from `backend/` with:

```powershell
python manage.py test apps.home.tests --noinput
```

| Group | Tests | Assertions exercised |
| --- | ---: | --- |
| Login credentials | 9 | Valid login and email whitespace handling. Wrong passwords, unknown email addresses, inactive accounts, and unverified accounts return 401. Missing or empty fields return 400. |
| Login cookies | 6 | Cookie issuance and attributes, configured lifetimes and SameSite policy, the configured refresh path, and absence of tokens from the response body. |
| Access-cookie authentication | 8 | The administrator access-check route accepts a valid administrator access cookie. It rejects missing, invalid, expired, malformed, tampered, and wrong-type tokens, as well as access after account deactivation. |
| Refresh | 8 | A valid refresh request issues a new access token. Tests cover missing, invalid, expired, and wrong-type tokens, rotation, rejection of a previously rotated token, and deactivated accounts. |
| Logout | 6 | Logout succeeds with a valid refresh cookie and returns 401 without one. Tests check cookie clearing, blacklisting, and rejection when a logged-out refresh token is reused. |

## What the cookie tests establish

- The refresh-cookie path assertion compares the response to `AUTH_COOKIE_REFRESH_PATH`. The setting and the cookie path are currently `/`.
- The Secure-cookie assertion branches on the active settings module. The default local run checks that `Secure` is false. Login currently sets `Secure` to false in the view, and `prod.py` also sets `AUTH_COOKIE_SECURE` to false.
