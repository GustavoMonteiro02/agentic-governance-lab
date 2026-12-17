# Login Screen + Signup Auth

This version adds a real browser authentication flow on top of the existing backend RBAC model.

## What changed

- Added a login screen and signup screen to the web UI.
- Added bearer-session authentication for the frontend.
- Added password hashing using PBKDF2-SHA256 from the Python standard library.
- Added SQL-backed session records.
- Added first-account bootstrap behavior: the first user created with a password becomes `admin`; later signups become `viewer`.
- Removed the need to manually set `agw_api_key` in browser local storage for normal UI usage.
- Kept `APP_API_KEY` as a service-token fallback for scripts and API clients.
- Backoffice can now create users with optional initial passwords and change roles.

## Environment variables

```env
AUTH_ENABLED=true
APP_API_KEY=change_me_for_service_clients
AUTH_DEFAULT_ROLE=viewer
AUTH_ALLOW_SIGNUP=true
AUTH_SESSION_TTL_SECONDS=43200
AUTH_PASSWORD_MIN_LENGTH=8
```

## Recommended local test

1. Start the API with `AUTH_ENABLED=true`.
2. Open `http://127.0.0.1:8000`.
3. Create the first account in the signup form.
4. Confirm that the first account receives the `admin` role.
5. Open Security → Backoffice.
6. Create another user with role `analyst`, `reviewer`, or `viewer`.
7. Logout and login with the new user.
8. Confirm that backend permissions restrict protected pages/actions based on role.

## Security model

The UI now sends:

```text
Authorization: Bearer <session_token>
```

The backend resolves the session token to a SQL-backed user record and then enforces permissions from `ROLE_PERMISSIONS`.

When `AUTH_ENABLED=true`, the browser role selector is disabled because the current user role must come from the server-side user directory, not from a user-editable UI field.

## Notes

This is still a portfolio-grade auth implementation, not a full enterprise identity provider. For production, the next step would be integrating an external provider such as Microsoft Entra ID / Azure AD, Auth0, Okta, or an OAuth2/OIDC provider.
