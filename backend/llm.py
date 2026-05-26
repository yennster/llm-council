"""Backend dispatcher. Selects OpenRouter or local CLIs based on LLM_BACKEND env."""

from .config import BACKEND

if BACKEND == "local_cli":
    from .local_cli import query_model, query_models_parallel  # noqa: F401
elif BACKEND == "openrouter":
    from .openrouter import query_model, query_models_parallel  # noqa: F401
else:
    raise ValueError(
        f"Unknown LLM_BACKEND={BACKEND!r}. Set LLM_BACKEND to 'openrouter' or 'local_cli'."
    )
