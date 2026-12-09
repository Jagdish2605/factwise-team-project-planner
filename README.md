# FactWise — Team Project Planner

A Django-based team project management application that provides APIs for managing users, teams, project boards and tasks. The application implements all 18 API methods defined in the provided base classes, with persistent local storage, input validation, exception handling and formatted board exports.

## Features

- User creation, retrieval and profile management.
- Team creation, administration and membership management.
- Project board creation and lifecycle management.
- Task creation, assignment and status tracking.
- Business rule enforcement and input validation.
- Persistent storage using Django ORM and SQLite.
- Formatted text reports with task statistics and completion progress.
- HTTP API integration for all 18 required methods.
- 248 automated tests covering core functionality and HTTP integration.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development |
| Django 5.2 | Application framework and HTTP APIs |
| Django ORM | Database operations |
| SQLite | Local persistent storage |
| JSON | API request and response format |
| Django TestCase | Automated testing |
| Postman | Manual HTTP API verification |

## Project Structure

```text
factwise-python/
├── user_base.py
├── team_base.py
├── project_board_base.py
├── user_impl.py
├── team_impl.py
├── project_board_impl.py
├── manage.py
├── requirements.txt
├── README.md
├── ProblemStatement.md
├── .gitignore
├── db/
│   └── .gitkeep
├── out/
│   └── .gitkeep
├── planner/
│   ├── bootstrap.py
│   ├── models.py
│   ├── exceptions.py
│   ├── validators.py
│   ├── utils.py
│   ├── exporter.py
│   ├── views.py
│   ├── urls.py
│   ├── migrations/
│   └── tests/
└── planner_project/
    ├── settings.py
    ├── urls.py
    ├── asgi.py
    └── wsgi.py
```

The original base classes are preserved without modification. Their concrete implementations are provided in `user_impl.py`, `team_impl.py` and `project_board_impl.py`.

## Installation and Setup

### Prerequisites

- Python 3.12 or a compatible Python version
- pip
- Git, if cloning the repository

### 1. Navigate to the project directory

Open a terminal inside the extracted or cloned project directory containing `manage.py`.

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate the environment on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Initialize the database

```bash
python manage.py migrate
```

The application automatically creates the required storage directories. SQLite data is stored in `db/db.sqlite3`.

Database files are intentionally excluded from the submitted source code.

### 5. Verify the installation

```bash
python manage.py check
python manage.py test -v 1
```

### 6. Start the development server

```bash
python manage.py runserver 127.0.0.1:8000
```

The application is available at:

`http://127.0.0.1:8000/`

The root endpoint returns a JSON health-check response.

## Using the Python APIs

The concrete implementation classes can be imported directly after installing dependencies and applying database migrations.

```python
import json

from user_impl import UserImpl
from team_impl import TeamImpl
from project_board_impl import ProjectBoardImpl

users = UserImpl()
teams = TeamImpl()
boards = ProjectBoardImpl()

user_id = json.loads(
    users.create_user(
        json.dumps({
            "name": "developer",
            "display_name": "Project Developer"
        })
    )
)["id"]

team_id = json.loads(
    teams.create_team(
        json.dumps({
            "name": "Development Team",
            "description": "Software development",
            "admin": user_id
        })
    )
)["id"]

board_id = json.loads(
    boards.create_board(
        json.dumps({
            "name": "Website Project",
            "description": "Develop a website",
            "team_id": team_id,
            "creation_time": "2026-12-09T10:00:00Z"
        })
    )
)["id"]

task_id = json.loads(
    boards.add_task(
        json.dumps({
            "board_id": board_id,
            "title": "Design Login Page",
            "description": "Create the login interface",
            "user_id": user_id,
            "creation_time": "2026-12-09T10:00:00Z"
        })
    )
)["id"]

boards.update_task_status(
    json.dumps({
        "id": task_id,
        "status": "COMPLETE"
    })
)

boards.close_board(
    json.dumps({"id": board_id})
)

print(
    boards.export_board(
        json.dumps({"id": board_id})
    )
)
```

This example demonstrates the complete workflow from user creation to board export. Use unique user and team names when running the example repeatedly.

All request-based methods accept JSON strings and return JSON strings. Invalid requests raise exceptions.

## HTTP API Reference

The HTTP layer provides access to the same concrete implementation classes without duplicating business logic.

Base URL: `http://127.0.0.1:8000`

### User Management

| Method | Endpoint | Operation |
|---|---|---|
| POST | `/api/users/create/` | Create user |
| GET | `/api/users/list/` | List users |
| POST | `/api/users/describe/` | Describe user |
| PUT | `/api/users/update/` | Update user |
| POST | `/api/users/teams/` | Get user's teams |

### Team Management

| Method | Endpoint | Operation |
|---|---|---|
| POST | `/api/teams/create/` | Create team |
| GET | `/api/teams/list/` | List teams |
| POST | `/api/teams/describe/` | Describe team |
| PUT | `/api/teams/update/` | Update team |
| POST | `/api/teams/add-users/` | Add team members |
| POST | `/api/teams/remove-users/` | Remove team members |
| POST | `/api/teams/users/` | List team members |

### Board and Task Management

| Method | Endpoint | Operation |
|---|---|---|
| POST | `/api/boards/create/` | Create board |
| POST | `/api/boards/close/` | Close board |
| POST | `/api/tasks/create/` | Create task |
| PUT | `/api/tasks/update-status/` | Update task status |
| POST | `/api/boards/list/` | List open boards |
| POST | `/api/boards/export/` | Export board |

POST and PUT requests require a JSON body and the `Content-Type: application/json` header. Request structures follow the original base-class API contracts, subject to the assumptions documented below.

### Example HTTP Request

**POST `/api/users/create/`**

```json
{
    "name": "john",
    "display_name": "John Developer"
}
```

Successful response — HTTP 201:

```json
{
    "id": "<generated-user-uuid>"
}
```

Example error response:

```json
{
    "error": {
        "type": "ConflictError",
        "message": "User with name 'john' already exists."
    }
}
```

### HTTP Status Codes

| Status | Meaning |
|---|---|
| 200 | Successful operation |
| 201 | Resource created |
| 400 | Invalid request or validation error |
| 404 | Resource not found |
| 405 | Unsupported HTTP method |
| 409 | Conflict or business rule violation |
| 413 | Request body too large |
| 415 | Unsupported content type |
| 500 | Internal server or export error |

## Architecture and Design Decisions

### Separation of Responsibilities

The application separates database models, business logic, validation, utility functions, report generation and HTTP request handling.

The concrete API classes implement the required interfaces, while the HTTP layer delegates operations to those classes.

### Persistent Storage

SQLite was selected because it provides lightweight, file-based persistent storage without requiring a separate database server.

Django ORM manages relationships, queries, migrations and database constraints. Transactions are used for operations involving related database changes.

### Data Integrity

Database constraints enforce unique usernames, unique team names, unique board names within a team and unique task titles within a board.

UUIDs are used as resource identifiers. Timestamps are normalized to UTC and serialized in ISO 8601 format.

### Validation and Exception Handling

Reusable validators check JSON structures, required fields, string lengths, identifiers, timestamps, lists and permitted status values.

Custom exceptions distinguish invalid input, missing resources, conflicts, business rule violations and export failures.

### Board Export

The export operation generates a UTF-8 text report inside the `out/` directory containing:

- Board information and lifecycle status.
- Team and administrator details.
- Task counts grouped by status.
- Completion percentage and progress bar.
- Individual task descriptions and assignments.
- Report generation timestamp.

Unique filenames prevent previous exports from being overwritten.

The API returns the generated filename:

```json
{
    "out_file": "<generated-report-name>.txt"
}
```

## Assumptions and Business Rules

The following assumptions resolve ambiguities in the supplied problem statement:

1. The `description` field returned by `describe_user` represents the user's display name, since a separate user description is not collected during creation.
2. Usernames are immutable. Display names support up to 64 characters during creation and 128 characters during updates, as specified by the respective API contracts.
3. Usernames and team names are case-sensitive.
4. A team's administrator is automatically included as a team member.
5. The current administrator cannot be removed until another administrator is assigned.
6. Teams support a maximum of 50 members, including the administrator. Membership operations also accept a maximum of 50 user IDs per request.
7. Adding an existing member or removing a valid user who is not a member is treated as a no-op.
8. The `add_task` request includes `board_id` to identify the destination board. The `user_id` field identifies the assigned user.
9. Tasks can only be assigned to members of the board's team at creation time. Existing task assignments are retained if a member is subsequently removed.
10. New boards and tasks initially have the `OPEN` status.
11. A board can be closed only when all its tasks are complete. An empty board may also be closed.
12. Tasks cannot be added to or modified within a closed board.
13. Task statuses are restricted to `OPEN`, `IN_PROGRESS` and `COMPLETE`.
14. Operations without a specified response body return an empty JSON object.
15. Board exports are supported for both open and closed boards.

## Testing

The project contains 248 automated tests covering:

| Test Category | Tests |
|---|---:|
| Database models | 12 |
| Input validation | 33 |
| Utility functions | 17 |
| User APIs | 30 |
| Team APIs | 45 |
| Board and task APIs | 51 |
| Board export | 20 |
| HTTP integration | 40 |
| **Total** | **248** |

Run the complete test suite:

```bash
python manage.py test -v 1
```

Run HTTP integration tests separately:

```bash
python manage.py test planner.tests.test_http_api -v 2
```

All 248 tests passed during final verification, including testing in a newly created virtual environment with a fresh database. All 18 HTTP endpoints were also manually verified using Postman.

## Scope and Limitations

The application is designed for local assessment use. Authentication, authorization, production deployment and distributed concurrency management are outside the current scope.

SQLite is suitable for the intended local workload. Higher-concurrency deployments would require additional concurrency controls and production infrastructure.

## Submission Notes

The submission contains source code, database migrations, automated tests, dependency declarations and documentation.

Database files, virtual environments, installed libraries, Python caches and generated reports are intentionally excluded. The database and output files can be recreated using the provided setup instructions.