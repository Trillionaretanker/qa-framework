import uuid


def unique_project_name(prefix: str = "QA Project") -> str:
    """Namespaces test data per run so parallel workers / parallel CI runs
    never collide on the same project name (see part2 doc, 'parallel
    execution' open question)."""
    return f"{prefix} {uuid.uuid4().hex[:8]}"
