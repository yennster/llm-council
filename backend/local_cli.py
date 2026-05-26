"""Local CLI client. Invokes vendor CLIs (claude, gemini, codex, ...) as subprocesses.

Each "model" identifier maps to an entry in LOCAL_CLI_COMMANDS that describes how
to invoke a CLI and how to parse its stdout. The public surface matches
openrouter.py so council.py can swap backends transparently.
"""

import asyncio
import json
from typing import List, Dict, Any, Optional

from .config import LOCAL_CLI_COMMANDS


async def query_model(
    model: str,
    messages: List[Dict[str, str]],
    timeout: float = 300.0,
) -> Optional[Dict[str, Any]]:
    """Invoke the local CLI configured for `model` and return its response."""
    cfg = LOCAL_CLI_COMMANDS.get(model)
    if cfg is None:
        print(f"Error querying {model}: no entry in LOCAL_CLI_COMMANDS")
        return None

    argv = list(cfg["argv"])
    parser = cfg.get("parser", "plain")
    use_stdin = cfg.get("stdin", True)

    prompt = _messages_to_prompt(messages)
    if not use_stdin:
        argv.append(prompt)

    proc = None
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdin=asyncio.subprocess.PIPE if use_stdin else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdin_bytes = prompt.encode("utf-8") if use_stdin else None
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(stdin_bytes),
            timeout=timeout,
        )
    except FileNotFoundError:
        print(f"Error querying {model}: command not found ({argv[0]!r}). Is the CLI installed and on PATH?")
        return None
    except asyncio.TimeoutError:
        print(f"Error querying {model}: timed out after {timeout}s")
        if proc is not None:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        return None
    except Exception as e:
        print(f"Error querying {model}: {e}")
        return None

    if proc.returncode != 0:
        err = stderr.decode("utf-8", "replace").strip()[:500]
        print(f"Error querying {model}: exit={proc.returncode} stderr={err!r}")
        return None

    content = _parse_output(stdout.decode("utf-8", "replace"), parser)
    if not content:
        return None
    return {"content": content, "reasoning_details": None}


async def query_models_parallel(
    models: List[str],
    messages: List[Dict[str, str]],
) -> Dict[str, Optional[Dict[str, Any]]]:
    """Fan out query_model across `models` concurrently."""
    tasks = [query_model(m, messages) for m in models]
    responses = await asyncio.gather(*tasks)
    return dict(zip(models, responses))


def _messages_to_prompt(messages: List[Dict[str, str]]) -> str:
    if len(messages) == 1 and messages[0].get("role") == "user":
        return messages[0].get("content", "")
    parts = []
    for m in messages:
        role = m.get("role", "user").upper()
        parts.append(f"{role}: {m.get('content', '')}")
    return "\n\n".join(parts)


def _parse_output(text: str, parser: str) -> str:
    if parser == "claude_json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return text.strip()
        return (data.get("result") or data.get("content") or text).strip()

    if parser == "codex_jsonl":
        # `codex exec --json` emits one JSON event per line. The final assistant
        # message is whichever event last carried a string `message`/`content`.
        last = None
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                evt = json.loads(line)
            except json.JSONDecodeError:
                continue
            for key in ("message", "content", "response", "text"):
                val = evt.get(key)
                if isinstance(val, str) and val.strip():
                    last = val
                    break
        return (last or text).strip()

    return text.strip()
