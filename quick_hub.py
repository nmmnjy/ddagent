"""Quick entrypoint for the local multi-agent hub.

Usage:
  python quick_hub.py list
  python quick_hub.py run --agent assistant --op chat --message "帮我整理今天任务"
"""

from __future__ import annotations

import argparse

from core.agent_hub import get_hub_manager
from tools import register_all_tools


def main() -> None:
    register_all_tools()
    hub = get_hub_manager()

    parser = argparse.ArgumentParser(description="Run local multi-agent hub")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("list", help="List available agents")

    run_cmd = sub.add_parser("run", help="Run one agent operation")
    run_cmd.add_argument("--agent", required=True, help="Agent ID")
    run_cmd.add_argument("--op", required=True, help="Operation ID")
    run_cmd.add_argument("--message", required=True, help="Input message")
    run_cmd.add_argument("--session", required=False, help="Optional session ID")

    args = parser.parse_args()

    if args.command == "list":
        for agent in hub.list_agents():
            print(f"- {agent['name']} ({agent['id']})")
            for op in agent["operations"]:
                print(f"    * {op['name']} ({op['id']})")
        return

    if args.command == "run":
        result = hub.run(
            agent_id=args.agent,
            operation_id=args.op,
            message=args.message,
            session_id=args.session,
        )
        print(f"run_id: {result.run_id}")
        print(f"session_id: {result.session_id}")
        print(f"success: {result.success}")
        if result.error:
            print(f"error: {result.error}")
        print("\n=== output ===")
        print(result.output)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
