"""The install of a delivery: the command of `[delivery] install`, run last.

A landing and a release end by running it at the top of the work tree of main, once what they
make stands. It answers a Said and raises nothing, so the caller never loses the lines of the
delivery it ends: a status other than 0 is the one failure, as for the gate, and it undoes nothing.
"""

import json
from pathlib import Path
from typing import assert_never

from flowgraph.development.commit import Said
from flowgraph.development.gate import RunGate
from flowgraph.record import DELIVERY_INSTALL, InstalledBy, Installing
from flowgraph.record.layers import NotInstalled

# The status a delivery ends with when its install fails.
INSTALL_FAILED = 2


def install_said(install: Installing, top: Path, run_step: RunGate, stands: str) -> Said:
    """Run the install at the top, when the record names one; what to say of it.

    Nothing runs and nothing is said for no install. A pass says the command passed; a failure
    says nothing on the output, warns with the key, the command, its status and `stands` -- what
    the delivery keeps, as "the landing stands" -- and ends with the status 2.
    """
    match install:
        case NotInstalled():
            return Said("")
        case InstalledBy(command):
            status = run_step(command, top)
            if status == 0:
                return Said(f"installed: {command} passed\n")
            written = f"{DELIVERY_INSTALL} = {json.dumps(command)}"
            warning = f"fgraph: error: {written} exited with status {status} -- {stands}\n"
            return Said("", warning, INSTALL_FAILED)
        case _ as unreachable:
            assert_never(unreachable)
