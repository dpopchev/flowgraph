"""The value of the option --case of add story: one case, its input and its output."""

import argparse

# What separates the input of a case from its output.
ARROW = "=>"


def case_split(text: str) -> tuple[str, str]:
    """The input and the output of a case given as `INPUT=>OUTPUT`, each stripped.

    The text is split at the first arrow, so an output may hold more. Raises ArgumentTypeError
    when the text holds no arrow; a blank side is refused by make_cases.
    """
    given, arrow, output = text.partition(ARROW)
    if not arrow:
        raise argparse.ArgumentTypeError(f"{text!r} is not INPUT{ARROW}OUTPUT")
    return given.strip(), output.strip()
