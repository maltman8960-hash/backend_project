# Event Booking API

A REST API built with Flask, SQLAlchemy, PostgreSQL, JWT authentication, Gunicorn, and Docker Compose.

## Features

- User registration and login
- Secure password hashing
- JWT authentication
- Role-based authorization
- Event creation, retrieval, updating, and deletion
- Event ownership protection
- Event bookings
- Pagination
- Consistent JSON error responses for application-level errors
- Database migrations using Flask-Migrate and Alembic
- Persistent PostgreSQL storage

## 1. Prerequisites

Required:

- Docker
- Docker Compose
- Git (recommended)
- curl or Postman for API testing

Optional for development outside Docker:

- Python
- Python virtual environment (venv)
- Dependencies listed in `requirements.txt`

Python does not need to be installed locally to run the application inside Docker.

## 2. Configuration

Open a terminal in the project directory.

Copy `.env.example` to `.env`.

Windows Command Prompt:

```cmd
copy .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Open `.env` and configure the following environment variables:

```env
POSTGRES_USER=backend_user
POSTGRES_PASSWORD=backend_dev_password
POSTGRES_DB=event_booking

DATABASE_URL=postgresql+psycopg://backend_user:backend_dev_password@db:5432/event_booking

SECRET_KEY=replace_with_generated_secret

PORT=5000
```

Generate a secure secret key using Python if available:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Replace the `SECRET_KEY` placeholder with the generated value.

### Configuration notes

- The PostgreSQL hostname is `db`, which is the Docker Compose database service name.
- The username, password, and database name in `DATABASE_URL` must match the PostgreSQL configuration.
- Special characters in database credentials may require URL encoding in `DATABASE_URL`.
- The example database password is for local development only.
- Never commit the actual `.env` file or secret keys to Git.
- Changing PostgreSQL initialization credentials after a database volume has been created does not automatically change existing database credentials.

## 3. Build and start the application

For the first startup, build the application image:

```bash
docker compose up --build -d
```

For subsequent startups:

```bash
docker compose up -d
```

Check container status:

```bash
docker compose ps
```

The application uses two services:

| Service | Description |
|---|---|
| web | Flask API running with Gunicorn |
| db | PostgreSQL 16 database |

The PostgreSQL container should report a healthy status.

The API is available at:

http://127.0.0.1:5000

## 4. Apply database migrations

Run the database migrations inside the web container:

```bash
docker compose exec web flask --app wsgi db upgrade --directory /app/backend_project/migrations
```

Verify the current migration revision:

```bash
docker compose exec web flask --app wsgi db current --directory /app/backend_project/migrations
```

The current project migration head is:

```text
db8745233ac7 (head)
```

The migrations create the following application tables:

- users
- events
- bookings

Alembic also creates its migration tracking table, `alembic_version`.

## 5. Verify the application

The following curl examples use Windows Command Prompt syntax.

### Health check

```cmd
curl -i http://127.0.0.1:5000/health
```

Expected status: `200 OK`

Expected response:

```json
{"status":"healthy"}
```

### Register a user

```cmd
curl -i -X POST http://127.0.0.1:5000/auth/register -H "Content-Type: application/json" -d "{\"username\":\"demo_user\",\"email\":\"demo_user@example.com\",\"password\":\"DemoPassword2027!\"}"
```

Expected status: `201 CREATED`

Use a unique username and email if the example account already exists.

### Login

```cmd
curl -i -X POST http://127.0.0.1:5000/auth/login -H "Content-Type: application/json" -d "{\"username\":\"demo_user\",\"password\":\"DemoPassword2027!\"}"
```

Expected status: `200 OK`

The response contains a JWT access token, token type, expiration time, and user information.

Copy the access token and store it in a temporary environment variable:

```cmd
set "TOKEN=PASTE_YOUR_ACCESS_TOKEN_HERE"
```

### Create an event

```cmd
curl -i -X POST http://127.0.0.1:5000/events -H "Authorization: Bearer %TOKEN%" -H "Content-Type: application/json" -d "{\"title\":\"Demo Event\",\"description\":\"PostgreSQL test event\",\"location\":\"Charleston\",\"event_date\":\"2027-12-15T18:00:00\",\"capacity\":100}"
```

Expected status: `201 CREATED`

The event is automatically associated with the authenticated user.

### Retrieve events

```cmd
curl -i http://127.0.0.1:5000/events -H "Authorization: Bearer %TOKEN%"
```

Expected status: `200 OK`

The response contains the authenticated user's events with pagination information.

### Verify database persistence

Stop the Docker Compose stack:

```bash
docker compose down
```

Verify the database volume still exists:

```bash
docker volume ls
```

Restart the stack:

```bash
docker compose up -d
```

Check the health endpoint again:

```cmd
curl -i http://127.0.0.1:5000/health
```

Log in using the same account created before shutdown. Store the newly returned JWT in the `TOKEN` environment variable.

Retrieve the original events:

```cmd
curl -i http://127.0.0.1:5000/events -H "Authorization: Bearer %TOKEN%"
```

The previously created event should still exist with the same ID and information.

### Actual persistence test results

The persistence test was successfully completed on December 6, 2026 (December 7 UTC).

| Test | Actual result |
|---|---|
| PostgreSQL connection | Passed |
| Database migrations | Passed |
| User registration | 201 CREATED |
| JWT login | 200 OK |
| Event creation | 201 CREATED |
| Event retrieval before shutdown | 200 OK |
| Docker Compose shutdown | Passed |
| Database volume retained | Passed |
| Docker Compose restart | Passed |
| Health check after restart | 200 OK |
| Login after restart | 200 OK |
| Event retrieval after restart | 200 OK |
| User and event persistence | Passed |

The original test user and event both retained ID 1, and the event data remained unchanged.

Booking persistence was not included in this test.

## 6. Shut down the application

Stop and remove the containers and network:

```bash
docker compose down
```

This preserves the PostgreSQL named volume and stored database records.

### Completely reset the database (optional)

**WARNING: This permanently deletes the PostgreSQL database volume, including all users, events, bookings, and migration history.**

Only run this command if you intentionally want an empty database:

```bash
docker compose down -v
```

To initialize a fresh database afterward:

```bash
docker compose up -d
```

```bash
docker compose exec web flask --app wsgi db upgrade --directory /app/backend_project/migrations
```

## 7. API endpoints

| Method | Endpoint | Authentication |
|---|---|---|
| GET | /health | Public |
| POST | /auth/register | Public |
| POST | /auth/login | Public |
| GET | /users/me | JWT |
| GET | /users | Admin |
| GET | /events | JWT |
| POST | /events | JWT |
| GET | /events/{id} | Event owner |
| PATCH | /events/{id} | Event owner |
| DELETE | /events/{id} | Event owner |
| GET | /bookings | JWT |
| POST | /bookings | JWT |
| GET | /bookings/{id} | Booking owner |
| DELETE | /bookings/{id} | Booking owner |

## 8. Useful Docker commands

View container status:

```bash
docker compose ps -a
```

View application logs:

```bash
docker compose logs --tail=50 web
```

View database logs:

```bash
docker compose logs --tail=50 db
```

Rebuild after changing application code:

```bash
docker compose up --build -d
```

Open a Flask shell:

```bash
docker compose exec web flask --app wsgi shell
```

Open PostgreSQL:

```bash
docker compose exec db psql -U backend_user -d event_booking
```

List persistent Docker volumes:

```bash
docker volume ls
```

Validate Docker Compose configuration without displaying resolved environment values:

```bash
docker compose config --quiet
```

## 9. Technology stack

- Python 3.14
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- Alembic
- PostgreSQL 16
- Psycopg 3
- PyJWT
- Werkzeug
- Gunicorn
- Docker
- Docker Compose

## 10. Project status

The application successfully runs inside Docker Compose using PostgreSQL. User authentication, event creation, event retrieval, database migrations, and user and event persistence have been verified.

This configuration is intended for local development and testing. Additional security hardening, automated testing, backups, and deployment configuration are recommended before production use.