from __future__ import annotations

import time
from pathlib import Path

from agent.client import AgentApiClient
from agent.config import settings
from agent.processor import process_directory_once
from agent.state import AgentState


def run_agent_loop() -> None:
    client = AgentApiClient(settings.api_base_url)
    client.enroll(settings.enrollment_token, settings.device_name)
    state = AgentState(settings.state_db_path)
    watch_dir = Path(settings.watch_dir)
    output_dir = Path(settings.output_dir)

    while True:
        client.heartbeat()
        process_directory_once(client, state, watch_dir, output_dir)
        time.sleep(10)


if __name__ == "__main__":
    run_agent_loop()
