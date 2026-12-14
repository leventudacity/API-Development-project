# Trivia API — Backend

See the [main README](../README.md) for the full backend setup, environment
variables, PostgreSQL initialization, testing commands and API reference.

From this directory, after configuring `DATABASE_URL` and importing `trivia.psql`:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export FLASK_APP=flaskr
flask run --debug
```

Tests require a separate disposable PostgreSQL database configured via
`TEST_DATABASE_URL`; see the main README before running:

```bash
python -m unittest -v test_flaskr
```
