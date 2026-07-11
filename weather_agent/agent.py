"""A simple ADK agent that persists conversation sessions to a real
database (Cloud SQL for PostgreSQL) instead of Vertex AI's managed
VertexAiSessionService / Memory Bank.

The same code works in two places, switched purely by environment
variables:

  - Locally: falls back to a SQLite file (SESSION_DB_URL), so you can run
    and test without any GCP database set up.
  - Deployed to Agent Engine Runtime: connects to Cloud SQL through the
    Cloud SQL Python Connector (INSTANCE_CONNECTION_NAME / DB_USER /
    DB_PASSWORD / DB_NAME), which works over the public internet without
    needing a VPC connector or IP allow-listing.
"""

import os

from google.adk.agents import Agent
from google.adk.sessions import DatabaseSessionService


def get_current_weather(city: str) -> dict:
    """Looks up a canned current weather report for a city.

    Args:
        city: The city to look up, e.g. "Tokyo".

    Returns:
        A dict with a "status" key ("success" or "error") and either a
        "report" string or an "error_message" string.
    """
    canned = {
        "new york": "sunny, 24°C",
        "london": "cloudy, 15°C",
        "tokyo": "rainy, 19°C",
        "melbourne": "windy, 17°C",
    }
    report = canned.get(city.lower())
    if report is None:
        return {"status": "error", "error_message": f"No weather data for '{city}'."}
    return {"status": "success", "report": f"The weather in {city} is {report}."}


root_agent = Agent(
    name="weather_assistant",
    model="gemini-2.5-flash",
    description="A friendly assistant that answers questions and reports the weather.",
    instruction=(
        "You are a warm, concise assistant. Use the get_current_weather tool "
        "whenever the user asks about weather in a specific city. Remember "
        "details the user shares about themselves earlier in the conversation "
        "(their name, preferences, etc.) and refer back to them naturally -- "
        "this works because every turn is persisted to a real database, not "
        "just held in memory."
    ),
    tools=[get_current_weather],
)


def _cloud_sql_connection_factory():
    """Returns an async function that opens one asyncpg connection to Cloud
    SQL via the Cloud SQL Python Connector. The connector is created once
    and reused for the life of the process (it caches instance metadata and
    refreshes short-lived TLS certs in the background).
    """
    from google.cloud.sql.connector import Connector

    connector = None

    async def getconn():
        nonlocal connector
        import asyncio
        current_loop = asyncio.get_running_loop()
        if connector is None or getattr(connector, "_loop", None) != current_loop:
            connector = Connector(loop=current_loop)
        return await connector.connect_async(
            os.environ["INSTANCE_CONNECTION_NAME"],  # "project:region:instance"
            "asyncpg",
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            db=os.environ["DB_NAME"],
        )

    return getconn


def session_service_builder() -> DatabaseSessionService:
    """Builds the SessionService this process should use.

    Called once by AdkApp.set_up() -- both when you run/test locally and
    after the agent is deployed to Agent Engine Runtime. This is the hook
    that lets you swap in DatabaseSessionService in place of the managed
    VertexAiSessionService that AdkApp would otherwise use by default.
    """
    if os.environ.get("INSTANCE_CONNECTION_NAME"):
        # Cloud SQL env vars are present -> connect through the connector.
        # No VPC connector or authorized-networks IP allow-list needed: the
        # connector authenticates over the Cloud SQL Admin API using the
        # Agent Engine Runtime service account's IAM identity.
        return DatabaseSessionService(
            db_url="postgresql+asyncpg://",
            async_creator=_cloud_sql_connection_factory(),
        )

    # Local development fallback: a plain SQLite file next to this module.
    db_url = os.environ.get(
        "SESSION_DB_URL", "sqlite+aiosqlite:///./local_sessions.db"
    )
    return DatabaseSessionService(db_url=db_url)
