"""Test all rich scenarios — agent builds A2UI from skills guide alone."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from _shared import get_system_prompt, get_user_prompt, get_ido_connection, get_llm_config
from ido_client.adapters.pydanticai import create_toolset
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


async def run_scenario(name: str, mode: str = "park"):
    conn = get_ido_connection()
    toolset = create_toolset(**conn)
    cfg = get_llm_config()
    model = OpenAIChatModel(
        model_name=cfg["model"],
        provider=OpenAIProvider(base_url=cfg["base_url"], api_key=cfg["api_key"]),
    )
    agent = Agent(model=model, toolsets=[toolset], system_prompt=get_system_prompt(mode, name))

    print(f"\n{'=' * 70}")
    print(f"  {name.upper()} — {mode}")
    print(f"  Prompt: {get_user_prompt(name)[:150]}...")
    print(f"{'=' * 70}")

    result = await agent.run(get_user_prompt(name))
    for msg in result.new_messages():
        for part in msg.parts:
            if hasattr(part, "tool_name") and part.tool_name == "ido_send_task":
                args = getattr(part, "args", None)
                if args:
                    d = json.loads(args) if isinstance(args, str) else args
                    layout = d.get("a2ui_layout", [])
                    print(f"\n  Surface: {d.get('surface_type')}")
                    print(f"  Title: {d.get('surface_title')}")
                    print(f"  Layout: {len(layout)} components, {len(json.dumps(d))} chars")
                    for c in layout:
                        comp = c.get("component", "?")
                        props = c.get("props", {})
                        if "title" in props:
                            print(f"    [{comp}] {props['title'][:70]}")
                        elif "headers" in props:
                            print(f"    [{comp}] Table: {props['headers']}")
                        elif "data" in props:
                            print(f"    [{comp}] Chart: {len(props['data'])} bars — {props.get('title', '')}")
                        elif "markdown" in props:
                            print(f"    [{comp}] Markdown ({len(props['markdown'])} chars)")
                        elif "label" in props:
                            print(f"    [{comp}] \"{props['label']}\"")
                        elif "steps" in props:
                            print(f"    [{comp}] Stepper: {len(props['steps'])} steps")
                        else:
                            print(f"    [{comp}]")


async def main():
    for name in ["deploy", "budget", "product", "incident", "conference"]:
        mode = "notify" if name == "incident" else "park"
        await run_scenario(name, mode)


if __name__ == "__main__":
    asyncio.run(main())
