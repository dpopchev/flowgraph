"""The warning a command prints of what it does not yet do, where it still exits 0."""


def not_implemented(what: str) -> str:
    """The warning line, without its newline, that names what is not implemented yet."""
    return f"[WARN] not implemented yet: {what}"
