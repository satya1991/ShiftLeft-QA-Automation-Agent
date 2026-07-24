# Product Requirements Document: User Login Feature

## Overview
Implement a secure user login page that allows registered users to authenticate
using their email and password. The login page is the primary entry point for
all authenticated features of the application.

## User Stories
- **As a** registered user, **I want to** log in with my email and password,
  **so that** I can access my dashboard.
- **As a** user, **I want to** see clear error messages when login fails,
  **so that** I know what went wrong.
- **As a** user, **I want to** reset my password if I forget it,
  **so that** I can regain access.

## Functional Requirements
1. The login form must accept email and password.
2. Validate email format on the client side before submission.
3. Display inline validation errors for empty or malformed fields.
4. On successful login, redirect the user to `/dashboard`.
5. On failed login, display "Invalid email or password" without revealing
   which field is wrong.
6. Implement rate limiting: lock the account for 15 minutes after 5 failed
   attempts.
7. Provide a "Forgot Password?" link below the form.
8. Support "Remember Me" checkbox that extends the session to 30 days.

## Non-Functional Requirements
- Page must load in under 2 seconds on 3G networks.
- WCAG 2.1 AA accessibility compliance.
- All API calls use HTTPS.
- Passwords must never be logged or stored in plain text.

## UI Design Notes
- Single centered card layout with company logo at the top.
- Email input field with label "Email Address".
- Password input field with show/hide toggle.
- Primary "Sign In" button.
- Secondary "Forgot Password?" link.
- "Remember Me" checkbox.
- Error alert banner at the top of the form.

## API Endpoint
- **POST** `/api/auth/login`
  - Request: `{ "email": "string", "password": "string", "remember_me": boolean }`
  - Success (200): `{ "access_token": "string", "token_type": "bearer" }`
  - Failure (401): `{ "detail": "Invalid email or password" }`
  - Rate Limited (429): `{ "detail": "Too many attempts. Try again in 15 minutes." }`

## Acceptance Criteria
- [ ] User can log in with valid credentials.
- [ ] Invalid credentials show an error message.
- [ ] Empty form submission is blocked with inline errors.
- [ ] "Forgot Password?" navigates to `/forgot-password`.
- [ ] Rate limiting activates after 5 failures.
- [ ] Accessibility audit passes.
