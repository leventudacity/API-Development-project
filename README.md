# Trivia App — API Development and Documentation

A full-stack trivia application.

## Technology

- Python 3.10–3.13, Flask, Flask-CORS, Flask-SQLAlchemy and PostgreSQL
- React 16 / Create React App (starter frontend), Node.js 16.x and npm
- Python `unittest` with Flask's test client and database fixtures

## 1. Set up and run the backend

Install Python, PostgreSQL (with `psql` and `createdb` available on PATH), and
Node.js/npm. Start your local PostgreSQL service. 

On Windows PowerShell, activate with
`.venv\Scripts\Activate.ps1` and set variables with `$env:NAME = 'value'`.

From the project root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a fresh development database using your PostgreSQL role, which must
have permission to create the database. 

Replace `<user>` with your own role.
If the server requests a password, provide your local PostgreSQL password.

```bash
createdb -h localhost -U <user> trivia
psql -h localhost -U <user> -d trivia -v ON_ERROR_STOP=1 -f trivia.psql
```

The seed dump contains six categories and 19 questions. Load it only into a
fresh database; it creates the tables and populates them.

Configure the database URL in your shell. Replace placeholders, and URL-encode
special characters in the password. Do not commit credentials.

```bash
export DATABASE_URL='postgresql://<user>:<password>@localhost:5432/trivia'
export FLASK_APP=flaskr
flask run --debug
```

If local authentication allows a passwordless connection using the current
OS user, the default is `postgresql://localhost/trivia`. The app creates missing tables, but does not insert
seed questions automatically.

The API runs at `http://127.0.0.1:5000`. Smoke-test it before running React:

```bash
curl http://127.0.0.1:5000/categories
curl 'http://127.0.0.1:5000/questions?page=1'
curl -X POST http://127.0.0.1:5000/questions \
  -H 'Content-Type: application/json' -d '{"searchTerm":"title"}'
```

## 2. Run the frontend

Open a second terminal at the project root. With Node 16.x active:

```bash
cd frontend
npm ci
npm start
```

Visit `http://localhost:3000`. The existing development proxy forwards API
requests to port 5000. Use List to browse/filter/search/delete, Add to create
questions, and Play to start a quiz. Use `npm run build` for a production
frontend bundle. A production deployment must configure routing to the API;
this project's development proxy is not a production server configuration.

The quiz ends after five answered questions or when the chosen category has no
unseen questions. The answer is revealed after a guess. PUT is available via
API only; the original frontend has no edit screen.

## 3. Run backend tests

Create a separate, disposable test database:

```bash
createdb -h localhost -U <user> trivia_test
cd backend
source .venv/bin/activate
export TEST_DATABASE_URL='postgresql://<user>:<password>@localhost:5432/trivia_test'
python -m unittest -v test_flaskr
```

Tests create and reset their own deterministic fixtures; importing the seed
file into the test database is not necessary. **Do not point the tests at a
valuable database.** The test suite drops and recreates its model tables for
each test. It accepts PostgreSQL database names ending in `_test` only, or an
in-memory SQLite database. For a lightweight alternative after installing
Python dependencies:

```bash
TEST_DATABASE_URL='sqlite:///:memory:' python -m unittest -v test_flaskr
```

SQLite is not a replacement for the PostgreSQL integration run. Tests check
successful and erroneous endpoint calls, persisted create/update/delete,
pagination, filtering, substring search, quiz exhaustion and non-repetition,
CORS, and database error handling.

## 4. API reference

**Base URL:** `http://127.0.0.1:5000`

All responses are JSON, except automatic HTTP OPTIONS responses. Send
`Content-Type: application/json` with request bodies. No authentication is
required for this local educational API. CORS permits all origins without
credentialed requests; restrict origins and add authentication before exposing
it publicly.

Question representation:

```json
{
  "id": 20,
  "question": "What is the heaviest organ in the human body?",
  "answer": "The Liver",
  "category": 1,
  "difficulty": 4
}
```

The response keys `total_questions` and `current_category` match the actual
starter React code, rather than the camelCase names in some course examples.
`current_category` is the category name when filtered, otherwise `null`.
The category map uses string JSON keys; question category IDs are integers.

### GET /categories

- Fetch all categories.
- Request parameters: none. Request body: none.
- Success: `200 OK`.

```json
{
  "success": true,
  "categories": {
    "1": "Science",
    "2": "Art",
    "3": "Geography",
    "4": "History",
    "5": "Entertainment",
    "6": "Sports"
  }
}
```

- Errors: `500` if the database operation fails.

### GET /questions?page=1

- Return up to 10 questions, ordered by ID, and the total count across all pages.
- Query parameters: `page` (optional positive integer, default `1`). No body.
- Success: `200 OK`. An empty database returns an empty first page.
- Example response (question array abbreviated for readability):

```json
{
  "success": true,
  "questions": [
    {"id": 2, "question": "What movie earned Tom Hanks his third straight Oscar nomination, in 1996?", "answer": "Apollo 13", "category": 5, "difficulty": 4}
  ],
  "total_questions": 19,
  "current_category": null,
  "categories": {"1": "Science", "2": "Art", "3": "Geography", "4": "History", "5": "Entertainment", "6": "Sports"}
}
```

- Errors: `400` invalid page, `404` page past the last page (except page 1
  of an empty database), `500` database failure.

### GET /categories/{category_id}/questions

- Fetch all questions in a single category, ordered by ID (not paginated).
- Path parameters: `category_id` (integer, existing category ID). No body.
- Success: `200 OK`, including an empty array when the category has no questions.
- Example response (question array abbreviated):

```json
{
  "success": true,
  "questions": [
    {"id": 20, "question": "What is the heaviest organ in the human body?", "answer": "The Liver", "category": 1, "difficulty": 4}
  ],
  "total_questions": 3,
  "current_category": "Science"
}
```

- Errors: `404` category not found, `500` database failure.

### POST /categories/{category_id}/questions

- Alternative read-only category filter for the conflicting course instructions;
  GET is the preferred REST method and is used by the React frontend.
- Path parameters: `category_id` (integer). No request body or query parameters.
- Success: `200 OK` with the same response body as GET above:
  `success`, `questions`, `total_questions`, `current_category`.
- Errors: `404` unknown category, `500` database failure.

### POST /questions — create

- Create a question and persist it to PostgreSQL.
- Request parameters: none. Required JSON body fields: `question` and `answer`
  (nonblank strings), `category` (existing integer ID), and `difficulty`
  (integer from 1 to 5). Digit strings for numeric fields are accepted for
  compatibility with HTML selects. Leading/trailing text whitespace is trimmed.

```json
{
  "question": "What is the capital of Latvia?",
  "answer": "Riga",
  "category": 3,
  "difficulty": 2
}
```

- Success: `201 Created`.

```json
{"success": true, "created": 24}
```

- Errors: `400` invalid/non-object JSON, `422` missing or invalid fields,
  `500` database failure. IDs are assigned by the database.

### POST /questions — search

- When the JSON body contains `searchTerm`, the POST route performs search
  instead of creation. It returns all questions containing the term, ignoring
  case, ordered by ID. `%` and `_` are literal characters, not wildcards.
- Request parameters: none. JSON body: `searchTerm` (nonblank string).

```json
{"searchTerm": "penicillin"}
```

- Success: `200 OK`, including zero matches.

```json
{
  "success": true,
  "questions": [
    {"id": 21, "question": "Who discovered penicillin?", "answer": "Alexander Fleming", "category": 1, "difficulty": 3}
  ],
  "total_questions": 1,
  "current_category": null
}
```

- Errors: `400` invalid/non-object JSON, `422` invalid search term,
  `500` database failure. Clearing the frontend search restores the full list.

### DELETE /questions/{question_id}

- Permanently delete a question.
- Path parameters: `question_id` (integer). No body.
- Success: `200 OK`.

```json
{"success": true, "deleted": 24}
```

- Errors: `404` unknown/already deleted question, `500` database failure.

### PUT /questions/{question_id}

- Replace the editable fields of an existing question. The ID is unchanged.
- Path parameters: `question_id` (integer). JSON body uses all four required
  create fields and the same validation rules. Example:

```json
{"question": "What is Latvia's capital city?", "answer": "Riga", "category": 3, "difficulty": 1}
```

- Success: `200 OK`.

```json
{
  "success": true,
  "question": {"id": 24, "question": "What is Latvia's capital city?", "answer": "Riga", "category": 3, "difficulty": 1}
}
```

- Errors: `404` unknown question, `400` invalid/non-object JSON,
  `422` missing/invalid fields, `500` database failure.

### POST /quizzes

- Return one random unseen question from a category or all categories.
- Request parameters: none. Required JSON body: `previous_questions` (array
  of positive integer IDs) and `quiz_category` (object with `id`, where `0`
  selects all categories; optional `type` is descriptive and ignored).

```json
{"previous_questions": [20], "quiz_category": {"id": 1, "type": "Science"}}
```

- Success: `200 OK`. One possible response:

```json
{
  "success": true,
  "question": {"id": 21, "question": "Who discovered penicillin?", "answer": "Alexander Fleming", "category": 1, "difficulty": 3}
}
```

- If no unseen question remains, success response:

```json
{"success": true, "question": null}
```

- Errors: `400` invalid/non-object JSON, `422` invalid payload, `404` unknown
  category, `500` database failure. The client tracks previous question IDs;
  the server does not keep a quiz session.

### Error responses

The API uses Flask error handlers and a database rollback on SQLAlchemy errors.
All documented errors share this structure:

```json
{"success": false, "error": 404, "message": "resource not found"}
```

| Status | Message | Meaning |
| --- | --- | --- |
| 400 | bad request | Malformed JSON or invalid page |
| 404 | resource not found | Unknown route, resource, or out-of-range page |
| 405 | method not allowed | Unsupported HTTP method |
| 422 | unprocessable | Invalid or missing input fields |
| 500 | internal server error | Unexpected server or database failure |

## 5. Manual integration checklist

After the backend and frontend start successfully:

- List displays 10 questions on page 1 and 9 on page 2 with the original seed.
- Show Answer / Hide Answer changes answer visibility.
- Clicking a category shows only its questions; clicking Categories restores all.
- Searching `title` displays matching questions; an unmatched term shows none.
- Add a new question, then verify it appears in the list and after a reload.
- Delete that question, then reload to confirm it remains deleted.
- Play All and a specific category; verify no repeats and correct early finish.
- Run all automated tests against the separate PostgreSQL database.

## Project layout

- `backend/flaskr/__init__.py`: application factory, API and error handlers
- `backend/models.py`: ORM models and environment-based configuration
- `backend/test_flaskr.py`: automated integration tests
- `backend/trivia.psql`: starter PostgreSQL seed data, made portable by removing
  the obsolete PostgreSQL 11 OID setting and hard-coded owner commands
- `frontend/src/components/`: original React UI with integration corrections
- `.gitignore`: excludes local secrets, virtual environments and build files
