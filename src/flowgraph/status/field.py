"""The line of a field of fgraph show and brief, its later lines under the column of its first value."""


def field_line(label: str, text: str, width: int = 13, indent: int = 2) -> str:
    """The line of a field: its indented label, its text, each later line under the first value.

    A field of one line is the label and the text alone.
    """
    under = "\n" + " " * (indent + width)
    return f"{' ' * indent}{label:<{width}}{text.replace(chr(10), under)}\n"
