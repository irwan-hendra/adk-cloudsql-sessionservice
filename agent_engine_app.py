"""Builds the AdkApp used for both local testing (local_test.py) and
deployment (deploy.py). Keeping this in one place guarantees you deploy
exactly what you tested locally.
"""

from vertexai.agent_engines import AdkApp

from weather_agent.agent import root_agent, session_service_builder

adk_app = AdkApp(
    agent=root_agent,
    session_service_builder=session_service_builder,
)
