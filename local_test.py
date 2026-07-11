"""Quick local smoke test.

Runs against a local SQLite file by default (no GCP database needed), or
against Cloud SQL if you export INSTANCE_CONNECTION_NAME / DB_USER /
DB_PASSWORD / DB_NAME first. Requires GOOGLE_CLOUD_PROJECT (and ADC login)
so the agent can call the Gemini model.

Usage:
    python local_test.py
"""

import asyncio

from agent_engine_app import adk_app


async def main():
    session = await adk_app.async_create_session(user_id="local-user")
    session_id = session["id"]
    print(f"Created session: {session_id}\n")

    async def ask(message: str):
        print(f"User: {message}")
        async for event in adk_app.async_stream_query(
            user_id="local-user",
            session_id=session_id,
            message=message,
        ):
            for part in event.get("content", {}).get("parts", []):
                if "text" in part:
                    print(f"Agent: {part['text']}")
        print()

    await ask("Hi, I'm Sam. What's the weather in Tokyo?")
    # A second, separate call against the SAME session_id. If this correctly
    # recalls "Sam", session state is truly persisting through
    # DatabaseSessionService and not just living in local process memory.
    await ask("What's my name, and what did I just ask about?")

    print("Sessions currently stored for local-user:")
    listing = await adk_app.async_list_sessions(user_id="local-user")
    for s in listing.sessions:
        print(" -", s.id)


if __name__ == "__main__":
    asyncio.run(main())
