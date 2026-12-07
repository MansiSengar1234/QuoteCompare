# QuoteCompare

QuoteCompare is a proof of concept for comparing supplier quotations and helping users identify the best offer.

## Project status

This repository contains the initial backend foundation from **TASK-001: Project Foundation and Backend Bootstrap**. The backend uses FastAPI.

## Prerequisites

- Python 3.14
- Git

## Local setup

From the repository root, create and activate a virtual environment:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the project dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

The development requirements include the runtime dependencies from `requirements.txt`.
To install only runtime dependencies, use `python -m pip install -r requirements.txt`.

Copy the example settings file for local development:

```powershell
Copy-Item .env.example .env
```

## Run the backend

Start the application from the repository root:

```powershell
python -m uvicorn main:app --reload
```

The health check and interactive API documentation will be available at:

- Health check: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

## Run tests

With the virtual environment active and development dependencies installed, run:

```powershell
python -m pytest
```

## Initial backend structure

```text
api/        API routes and health check
core/       Configuration and logging
database/   Database integration (reserved for later tasks)
services/   Application services
tests/      Automated tests
main.py     FastAPI application entry point
```

## Configuration

Settings are loaded from environment variables, with `.env` used for local development. `.env.example` lists the available settings. Keep real credentials in `.env`; do not commit that file.
