# Repository Guidelines

## Project Structure & Module Organization

Webrem is a Django application using server-rendered templates and Supabase PostgreSQL. `config/` contains shared, development, production, and test settings plus ASGI/WSGI entry points. Feature apps live under `apps/`: `core/` owns the landing page and dashboard, `accounts/` handles authentication, and `reminders/` owns reminder data and flows. Project-wide templates belong in `templates/`, static assets in `static/`, and tests beside their app in `apps/<app>/tests/`. `docs/PROJECT.md` is the product and architecture specification; follow its staged implementation plan.

## Build, Test, and Development Commands

Use Python 3.14, matching `.python-version` and the deployment runtime target. In PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env  # then set a real local SECRET_KEY and DATABASE_URL
python manage.py migrate
python manage.py runserver
```

Run tests without touching Supabase using the test settings:

```powershell
$env:DJANGO_SETTINGS_MODULE = "config.settings.test"
python manage.py test
Remove-Item Env:DJANGO_SETTINGS_MODULE
```

Run `python manage.py check --deploy` to review production settings. Database commands require a valid Supabase PostgreSQL URL in `.env`.

## Coding Style & Naming Conventions

Follow PEP 8, use four spaces for Python indentation, and choose descriptive `snake_case` names for modules, functions, and variables. Use `PascalCase` for classes and Django models. Keep request handling in views and put reusable business rules in services or focused modules. Keep user-facing text in Turkish, preserve Django CSRF protections, and add comments only where they explain non-obvious reasoning. No formatter or linter is configured yet.

## Testing Guidelines

Use Django `TestCase` unless the project later adopts pytest-django. Name test modules `test_*.py` and test methods `test_<behavior>`. Cover validation, ownership boundaries, recurrence rules, and service behavior as features are added. Run `python manage.py test` after relevant changes; do not claim an unrun suite passed.

## Commits and Pull Requests

Use short imperative commit subjects, consistent with the existing history (for example, `Add account registration and login flows`). Pull requests should summarize behavior changes, note migrations and environment variables, list verification commands and results, link related issues when available, and include screenshots for interface changes.

## Security & Configuration

Never commit `.env`, credentials, database URLs, or push keys. Keep `.env.example` limited to variable names and safe placeholders. Enforce owner-scoped queries and server-side validation; do not disable CSRF or expose secrets in logs.

Keep Supabase and Vercel on their free plans. Do not upgrade plans, enable paid add-ons, or create paid resources. If a requirement cannot be met within the free tiers, stop before incurring cost and explain the limitation.
