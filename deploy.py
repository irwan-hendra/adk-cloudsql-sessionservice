"""Deploy / manage the agent on Vertex AI Agent Engine Runtime.

Usage:
    python deploy.py --create
    python deploy.py --update RESOURCE_ID
    python deploy.py --list
    python deploy.py --delete RESOURCE_ID

Requires these env vars (see .env.example):
    GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION, STAGING_BUCKET,
    INSTANCE_CONNECTION_NAME, DB_USER, DB_PASSWORD, DB_NAME
"""

import argparse
import os

import vertexai

from agent_engine_app import adk_app

PROJECT_ID = os.environ["GOOGLE_CLOUD_PROJECT"]
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1")
STAGING_BUCKET = os.environ["STAGING_BUCKET"]  # e.g. gs://my-staging-bucket

REQUIREMENTS = [
    "google-cloud-aiplatform[agent_engines,adk]",
    "google-adk[db]",
    "asyncpg",
    "cloud-sql-python-connector[asyncpg]",
    "cloudpickle",
    "pydantic",
]

# These become environment variables inside the deployed Agent Engine
# container. session_service_builder() in weather_agent/agent.py reads
# them at start-up to connect DatabaseSessionService to Cloud SQL.
ENV_VARS = {
    "INSTANCE_CONNECTION_NAME": os.environ["INSTANCE_CONNECTION_NAME"],
    "DB_USER": os.environ["DB_USER"],
    "DB_PASSWORD": os.environ["DB_PASSWORD"],
    "DB_NAME": os.environ["DB_NAME"],
}


def _resource_name(resource_id: str) -> str:
    return f"projects/{PROJECT_ID}/locations/{LOCATION}/reasoningEngines/{resource_id}"


def create(client, display_name):
    agent_engine = client.agent_engines.create(
        agent=adk_app,
        config={
            "display_name": display_name,
            "staging_bucket": STAGING_BUCKET,
            "requirements": REQUIREMENTS,
            "extra_packages": ["weather_agent"],
            "env_vars": ENV_VARS,
        },
    )
    print("Created:", agent_engine.api_resource.name)


def update(client, resource_id, display_name):
    agent_engine = client.agent_engines.update(
        name=_resource_name(resource_id),
        agent=adk_app,
        config={
            "display_name": display_name,
            "staging_bucket": STAGING_BUCKET,
            "requirements": REQUIREMENTS,
            "extra_packages": ["weather_agent"],
            "env_vars": ENV_VARS,
        },
    )
    print("Updated:", agent_engine.api_resource.name)


def list_agents(client):
    for agent_engine in client.agent_engines.list():
        print(
            agent_engine.api_resource.name,
            "-",
            agent_engine.api_resource.display_name,
        )


def delete(client, resource_id):
    client.agent_engines.delete(name=_resource_name(resource_id), force=True)
    print("Deleted:", resource_id)


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--create", action="store_true")
    group.add_argument("--update", metavar="RESOURCE_ID")
    group.add_argument("--list", action="store_true")
    group.add_argument("--delete", metavar="RESOURCE_ID")
    parser.add_argument(
        "--display_name", default="Weather Assistant (Cloud SQL sessions)"
    )
    args = parser.parse_args()

    client = vertexai.Client(project=PROJECT_ID, location=LOCATION)

    if args.create:
        create(client, args.display_name)
    elif args.update:
        update(client, args.update, args.display_name)
    elif args.list:
        list_agents(client)
    elif args.delete:
        delete(client, args.delete)


if __name__ == "__main__":
    main()
