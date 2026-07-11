# ADK Weather Assistant with Cloud SQL Session Persistence

This POC project implements a conversational AI agent using the **Agent Development Kit (ADK)** designed to deploy on Google Cloud's **Vertex AI Agent Engine Runtime (Reasoning Engine)**. 

By default, Reasoning Engines use Vertex AI's managed session service (`VertexAiSessionService`). This project demonstrates how to swap in a custom **Cloud SQL for PostgreSQL** session store using ADK's `DatabaseSessionService`, allowing conversation history and session states to be securely persisted in your own database.

---

## 📂 Project Layout

```
├── weather_agent/
│   ├── __init__.py
│   └── agent.py              # Root agent definition & DatabaseSessionService builder
├── agent_engine_app.py       # Bundles the agent and session builder into an AdkApp
├── local_test.py             # Local smoke test (uses SQLite by default)
├── query_db.py               # Dialect-agnostic SQL database viewer (inspects tables/sessions)
├── query_agent.py            # CLI script to test/query the deployed agent
├── deploy.py                 # Handles Vertex AI deployment management (create, update, delete)
├── setup_cloudsql.sh         # Shell script to provision Cloud SQL, database, and IAM roles
├── requirements.txt          # Python pip dependencies
├── pyproject.toml            # Project package configuration and dependencies
└── .env.example              # Template for environment variables
```

---

## ⚙️ Setup & Prerequisites

### 1. Install Dependencies
Ensure you have `uv` installed, then synchronize the environment:
```bash
uv sync
```

### 2. Configure Environment Variables
Copy the template to `.env` and fill in your GCP project details:
```bash
cp .env.example .env
# Edit .env with your project ID, staging bucket name, and db credentials
```

### 3. Provision Cloud SQL Infrastructure
Run the setup script to enable required APIs, create a PostgreSQL instance, initialize the database, and grant IAM connection client roles to the default Reasoning Engine service agent:
```bash
./setup_cloudsql.sh
```
*Make sure to copy the printed `INSTANCE_CONNECTION_NAME` from the script output back into your `.env`.*

---

## 💻 Local Testing

### SQLite Fallback (Offline)
By default, if `INSTANCE_CONNECTION_NAME` is not set in your environment, the session builder automatically falls back to a local SQLite database (`local_sessions.db`). Run the local smoke test:
```bash
uv run local_test.py
```

### Cloud SQL (Online)
To run the local test directly against your Cloud SQL instance, export the variables from `.env` first:
```bash
set -a; source .env; set +a
uv run local_test.py
```

---

## 🚀 Deployment

To deploy the agent as a managed Reasoning Engine resource:
```bash
set -a; source .env; set +a
uv run deploy.py --create
```
This builds a package bundle, uploads it to your staging bucket, and deploys it. On success, it prints your Reasoning Engine's resource ID (e.g. `projects/12345/locations/us-central1/reasoningEngines/67890`).

---

## 🧪 Interacting with the Deployed Agent

### 1. Send Queries
Use the `query_agent.py` script with your Reasoning Engine ID:
```bash
uv run query_agent.py <RESOURCE_ID> "Hi, I'm Sam. What's the weather in London?"
# Returns: Created session: <SESSION_ID> ...
```

### 2. Continue the Session
Query again using the generated `session_id` to verify state memory:
```bash
uv run query_agent.py <RESOURCE_ID> "What's my name?" --session <SESSION_ID>
# Returns: "Your name is Sam."
```

---

## 🔍 Database Inspection

To view the sessions, table schemas, and exact message histories stored in your Cloud SQL database without configuring proxies, run the query utility:
```bash
set -a; source .env; set +a
uv run query_db.py
```
This script uses standard SQLAlchemy metadata reflection to list all tables (e.g., `sessions`, `events`), print their column types, and dump rows formatted as structured JSON.
# adk-cloudsql-sessionservice
