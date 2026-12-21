# Agents.md

This file describes the core setup and conventions for this backend. Use it when
adding features, changing configuration, or wiring new modules.

This guide covers application/runtime setup only. Test configuration is
intentionally out of scope.

## Reference implementation

For concrete examples of the files and conventions described here, inspect the
reference project path:

`D:\Programming and codings\mistri-nepal\Mistri-Nepal-Backend`

Use that path as a reference for the core setup only. Do not copy test
configuration, `.env` files, secrets, generated uploads, or cache files.

## Stack

- **Python 3.13+**
- **uv** for virtual environments, locked dependencies, and command execution
- **FastAPI** for the REST API and OpenAPI docs
- **Uvicorn** for serving the app
- **Pydantic v2** for schemas and **pydantic-settings** for environment config
- **SQLAlchemy 2.0 async** with **asyncpg** for database access
- **PostgreSQL** as the primary database
- **Alembic** for schema migrations
- **PyJWT** and **pwdlib/Argon2** for authentication
- **Cloudinary** for remote media storage, when enabled

The project is an application, not an installed package: there is no
`[build-system]` or `[project.scripts]` section. Run tools through `uv run`.

## Layout

```text
app/
  main.py
  core/
    app/app_health.py
    config/config.py
    config/cloudinary_config.py
    config/logging_config.py
    db/database.py
    security/security.py
    security/authorization.py
    utils/string_utils.py
  common/
    enum/
    models/timestamp_mixin.py
    schema/
    pagination.py
  modules/
    auth/
    users/
    <feature>/
alembic/
  env.py
  versions/
.env.example
.python-version
pyproject.toml
uv.lock
alembic.ini
```

Feature modules follow this structure:

```text
app/modules/<feature>/
  router.py        # APIRouter endpoints; parses requests; calls services
  schemas.py       # Pydantic request/response models
  service.py       # Business logic and database queries
  models.py        # SQLAlchemy ORM models
  dependencies.py  # Optional injectable providers
  __init__.py
```

Keep routers thin. Business logic, validation beyond schema rules, and database
queries belong in services.

## Local setup

Prerequisites:

- Python 3.13 or newer
- PostgreSQL
- uv
- Any external accounts required by enabled integrations, such as Cloudinary

Setup commands:

```powershell
uv sync
Copy-Item .env.example .env
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

Before running migrations, create the database and set `DATABASE_URL` and the
`DB_*` variables in `.env`.

The async database URL must use the async driver:

```dotenv
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/your_db
```

API docs are available at:

- `/docs`
- `/redocs`
- `/openapi.json`

Application routes are mounted under `API_VERSION_PREFIX`, defaulting to
`/api/v1`.

## Configuration

Configuration is centralized in `app/core/config/config.py`:

- A single `Settings(BaseSettings)` class reads values from `.env`.
- `env_file = ".env"` and `case_sensitive = True` are configured.
- `settings = Settings()` is exported and imported throughout the app.
- `ALLOWED_ORIGINS` is typed as `list[str]`; a field validator accepts a
  JSON-like string or a comma-separated string.

Configuration groups:

- App: `APP_NAME`, `APP_VERSION`, `API_VERSION_PREFIX`, `DEBUG`
- Database: `DATABASE_URL`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`,
  `DB_NAME`
- Optional infrastructure: `REDIS_URL`
- JWT: `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_DAYS`,
  `REFRESH_TOKEN_EXPIRE_DAYS`
- Security: `BCRYPT_ROUNDS`
- CORS: `ALLOWED_ORIGINS`
- Uploads: `MAX_UPLOAD_SIZE`, `UPLOAD_DIR`
- Integrations: Cloudinary, Firebase, payment providers, or other services

Cloudinary settings are required by the current startup path. If Cloudinary is
not needed, remove both the settings fields and the `configure_cloudinary()` call
from the lifespan handler.

Never commit `.env`, service account files, private keys, or production secrets.

## Application entry point

`app/main.py` is the composition root. It:

- Creates the `FastAPI` app using settings for title/version
- Configures docs URLs
- Runs startup work through an async lifespan handler
- Adds `CORSMiddleware` using `settings.ALLOWED_ORIGINS`
- Registers global exception handlers:
  - generic exceptions → `500`
  - `RequestValidationError` → `400` with a list of messages
  - `ResponseValidationError` → `500` with a list of messages
- Sets `app.router.prefix = settings.API_VERSION_PREFIX`
- Includes the health router and all feature routers

To expose a new feature module, import its router in `app/main.py` and include it
with `app.include_router(...)`.

## Database layer

`app/core/db/database.py` owns database setup:

- `engine`: async engine created from `settings.DATABASE_URL`
- `AsyncSessionLocal`: async session factory with `expire_on_commit=False`
- `sync_engine`: sync engine built from `DB_*` settings for Alembic/admin scripts
- `SyncSessionLocal`: sync session factory
- `Base`: shared `DeclarativeBase`
- `get_db()`: FastAPI dependency that yields an `AsyncSession`, commits on
  success, rolls back on error, and closes the session

All ORM models inherit from `Base`. Timestamped models also inherit
`app/common/models/timestamp_mixin.py::TimestampMixin`, which provides
`created_at` and `updated_at`.

Async SQLAlchemy rules:

- Use `select(...)` and `await db.execute(...)`.
- Use `scalar_one_or_none()`, `scalars().all()`, or `scalar_one()` explicitly.
- Use `selectinload(...)` for relationships needed in responses.
- Avoid implicit lazy loading inside async request handling.
- Services generally commit and refresh explicitly; `get_db()` provides a final
  commit/rollback guard.

## Authentication and authorization

`app/core/security/security.py` provides:

- Password hashing via `PasswordHash.recommended()`
- `get_password_hash()` and `verify_password()`
- `create_access_token()` and `create_refresh_token()` using PyJWT
- `decode_token()`
- `get_current_user()`, a Bearer-token FastAPI dependency

The JWT payload schema lives in the auth module. It usually contains:

- `sub`: user ID
- `role`: user role enum
- `full_name`: display name

Protected routes use:

```python
current_user: JwtPayload = Depends(get_current_user)
```

`app/core/security/authorization.py` contains an optional `authorize` dependency
that checks the current role against `Authorization` rows for the request path
and HTTP method. Use it for DB-backed path/method permissions; omit it when not
needed.

Service providers should be centralized in each module's `dependencies.py`, for
example:

```python
def get_user_service(db: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(db)
```

## Migrations

Alembic is configured through `alembic.ini` and `alembic/env.py`.

Conventions:

- `script_location = %(here)s/alembic`
- `sqlalchemy.url` is overridden in `env.py` from `settings.DATABASE_URL`
- `target_metadata = Base.metadata`
- Every ORM model must be imported in `alembic/env.py` so autogenerate sees it
- Online migrations use an async engine and `connection.run_sync(...)`
- Type comparison is enabled so column type changes are detected

Commands:

```powershell
uv run alembic revision --autogenerate -m "describe the schema change"
uv run alembic upgrade head
uv run alembic downgrade -1
```

Review generated migrations before applying them.

## Shared helpers

- `app/common/models/timestamp_mixin.py`: reusable timestamp columns
- `app/common/pagination.py`: `PaginationQuery`, `PaginationMeta`, and generic
  `PaginatedResponse[T]`
- `app/common/enum/`: enums shared by ORM models and Pydantic schemas
- `app/core/config/logging_config.py`: shared stdout logger
- `app/core/utils/string_utils.py`: string/ID helpers
- `app/core/pydantic_middleware/custom_typedecorator.py`: `PydanticType`, a
  SQLAlchemy `TypeDecorator` for storing Pydantic models as PostgreSQL JSONB

Use the generic response wrappers when returning paginated data. Response schemas
that map from ORM objects should set `model_config = ConfigDict(from_attributes=True)`.

## Adding a feature

1. Create `app/modules/<feature>/` with `router.py`, `schemas.py`, `service.py`,
   `models.py`, and `__init__.py`.
2. Define ORM models using `Base` and `TimestampMixin` where appropriate.
3. Define Pydantic request/response schemas.
4. Implement async service functions that accept `AsyncSession`.
5. Create an `APIRouter` with a module prefix and tags.
6. Add injectable providers to `dependencies.py` when a service is shared.
7. Import the model in `alembic/env.py`.
8. Generate and review the migration, then apply it.
9. Include the router in `app/main.py`.

Use string references and `TYPE_CHECKING` for relationships that would otherwise
create circular imports between modules.

## Out of scope

Test tooling, fixtures, test-only dependencies, and test database configuration
are intentionally not described in this file. Maintain them separately.
