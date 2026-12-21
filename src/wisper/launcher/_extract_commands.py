from __future__ import annotations

import json
import re


def _extract_commands(text: str) -> list[dict]:
    """
    Extract one or more {app_name, action} commands from LLM output.

    Handles:
    - JSON array  [{"app_name": "Discord", "action": "open"}, ...]
    - Single dict {"app_name": "Discord", "action": "open"}
    - Markdown fences, prose prefix/suffix, single-quoted dicts
    - Any number of commands in one response
    """
    # Strip markdown code fences first
    cleaned = re.sub(r"```(?:json)?\s*", "", text)
    cleaned = re.sub(r"```\s*$", "", cleaned).strip()

    def _parse_item(obj: object) -> dict | None:
        if isinstance(obj, dict) and "app_name" in obj and "action" in obj:
            return obj
        return None

    # 1. Direct parse — handles clean array or single dict
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, list):
            return [r for r in map(_parse_item, parsed) if r]
        item = _parse_item(parsed)
        if item:
            return [item]
    except json.JSONDecodeError:
        pass

    # 2. Find a [...] array anywhere in the text
    m_arr = re.search(r"\[.*?\]", cleaned, re.DOTALL)
    if m_arr:
        try:
            parsed = json.loads(m_arr.group(0))
            if isinstance(parsed, list):
                items = [r for r in map(_parse_item, parsed) if r]
                if items:
                    return items
        except json.JSONDecodeError:
            pass

    # 3. Collect every {...} block — single-command responses and tiny-model output
    commands: list[dict] = []
    for block in re.findall(r"\{[^{}]*\}", cleaned):
        for candidate in (block, block.replace("'", '"')):
            try:
                item = _parse_item(json.loads(candidate))
                if item and item not in commands:
                    commands.append(item)
                    break
            except json.JSONDecodeError:
                pass
    return commands
