"""Talk to the already-deployed agent on Agent Engine Runtime.

Usage:
    python query_agent.py RESOURCE_ID "your message here"
    python query_agent.py RESOURCE_ID "follow-up message" --session SESSION_ID
"""

import argparse
import asyncio
import os

import vertexai

PROJECT_ID = os.environ["GOOGLE_CLOUD_PROJECT"]
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("resource_id", help="Agent Engine reasoningEngine ID")
    parser.add_argument("message")
    parser.add_argument("--user", default="demo-user")
    parser.add_argument("--session", help="Reuse an existing session ID")
    args = parser.parse_args()

    client = vertexai.Client(project=PROJECT_ID, location=LOCATION)
    remote_app = client.agent_engines.get(
        name=(
            f"projects/{PROJECT_ID}/locations/{LOCATION}"
            f"/reasoningEngines/{args.resource_id}"
        )
    )

    session_id = args.session
    if not session_id:
        session = await remote_app.async_create_session(user_id=args.user)
        session_id = session["id"]
        print(f"Created session: {session_id}  (pass --session {session_id} to continue it)\n")

    async for event in remote_app.async_stream_query(
        user_id=args.user,
        session_id=session_id,
        message=args.message,
    ):
        for part in event.get("content", {}).get("parts", []):
            if "text" in part:
                print("Agent:", part["text"])


if __name__ == "__main__":
    asyncio.run(main())
