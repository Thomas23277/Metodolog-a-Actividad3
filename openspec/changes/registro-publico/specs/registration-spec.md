## ADDED Requirements

### Requirement: Public user registration
The system SHALL allow any unauthenticated user to create an account by providing email, password, nombre, apellido, and tenant_slug.
The system SHALL validate that the tenant_slug corresponds to an existing, active tenant.
The system SHALL validate that the email is unique within the tenant (no duplicate emails per tenant).
The system SHALL validate that the password is at least 8 characters long.
The system SHALL assign the "docente" role to the newly created user via an Asignacion record.
The system SHALL auto-login the user after successful registration, returning access_token and refresh_token identical to the login flow.
The system SHALL apply rate limiting to the registration endpoint (3 attempts per 60 seconds per IP+email).

#### Scenario: Successful registration
- **WHEN** an unauthenticated user sends a valid POST /api/v1/auth/register with email, password (≥8 chars), nombre, apellido, and an existing tenant_slug
- **THEN** the system creates a new Usuario with the provided data
- **THEN** the system creates an Asignacion linking the user to the "docente" role
- **THEN** the system creates a session (access_token + refresh_token)
- **THEN** the system returns 201 with access_token, refresh_token, and user info

#### Scenario: Duplicate email within tenant
- **WHEN** an unauthenticated user sends POST /api/v1/auth/register with an email that already exists in the target tenant
- **THEN** the system returns 409 Conflict with error message "El email ya está registrado en esta institución"

#### Scenario: Same email in different tenant
- **WHEN** an unauthenticated user sends POST /api/v1/auth/register with an email that exists in tenant A, targeting a different tenant B
- **THEN** the system creates the user successfully (emails are unique per tenant, not globally)

#### Scenario: Invalid tenant slug
- **WHEN** an unauthenticated user sends POST /api/v1/auth/register with a non-existent tenant_slug
- **THEN** the system returns 404 Not Found with error message "Institución no encontrada"

#### Scenario: Short password
- **WHEN** an unauthenticated user sends POST /api/v1/auth/register with a password shorter than 8 characters
- **THEN** the system returns 422 Unprocessable Entity with validation error for password

#### Scenario: Missing required fields
- **WHEN** an unauthenticated user sends POST /api/v1/auth/register without email, password, or tenant_slug
- **THEN** the system returns 422 Unprocessable Entity with validation errors for each missing field

#### Scenario: Rate limit exceeded
- **WHEN** an unauthenticated user exceeds 3 registration attempts per 60 seconds from the same IP with the same email
- **THEN** the system returns 429 Too Many Requests with error message "Too many attempts. Try again later."

#### Scenario: Registration page renders correctly
- **WHEN** an unauthenticated user navigates to /register
- **THEN** the system displays a registration form with fields: email, password, nombre, apellido, and tenant_slug
- **THEN** the form includes client-side validation matching server-side rules

#### Scenario: Link to registration on login page
- **WHEN** an unauthenticated user navigates to /login
- **THEN** the system displays a "Crear cuenta" link below the login form

#### Scenario: Successful registration redirects to dashboard
- **WHEN** a user completes a successful registration via the frontend form
- **THEN** the system stores the received tokens and redirects the user to the dashboard (/)
