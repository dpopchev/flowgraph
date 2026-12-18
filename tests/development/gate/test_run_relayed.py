"""The adapter that runs a check or a gate and reads its output to print it on (B-0238).

Against real commands in a temporary directory, with the writes of fgraph injected: a list that
keeps what it is given, and a write that refuses as a pipe does once its reader has closed.
"""

import os
import threading
from pathlib import Path

import pytest

from flowgraph.development.relay import run_relayed
from flowgraph.reader_gone import Reader, kept_writing

pytestmark = pytest.mark.edge


def pipes(number: int) -> bool:
    return False


def terminal(number: int) -> bool:
    return True


def apart(first: int, second: int) -> bool:
    return False


def together(first: int, second: int) -> bool:
    return True


def refusing(text: str) -> None:
    raise BrokenPipeError


def test_the_output_of_the_command_is_written_and_its_error_output_written_as_error(
    tmp_path: Path,
) -> None:
    out: list[str] = []
    err: list[str] = []
    status = run_relayed("echo one; echo two >&2", tmp_path, out.append, err.append, pipes, apart)
    assert (status, "".join(out), "".join(err)) == (0, "one\n", "two\n")


def test_the_command_runs_in_the_directory_and_exits_with_its_status(tmp_path: Path) -> None:
    (tmp_path / "work.txt").touch()
    status = run_relayed("test -f work.txt; exit 3", tmp_path, str, str, pipes, apart)
    assert status == 3


def test_a_command_whose_output_the_writer_refuses_runs_to_its_end(tmp_path: Path) -> None:
    reader = Reader()
    write = kept_writing(reader, refusing)
    status = run_relayed("seq 1 300000 && touch done", tmp_path, write, write, pipes, apart)
    assert (status, (tmp_path / "done").is_file(), reader.gone) == (0, True, True)


def test_much_on_stderr_while_stdout_is_not_read_does_not_hang(tmp_path: Path) -> None:
    ended: list[int] = []

    def run() -> None:
        command = "seq 1 300000 >&2; echo out; touch done"
        ended.append(run_relayed(command, tmp_path, str, str, pipes, apart))

    runner = threading.Thread(target=run, daemon=True)
    runner.start()
    runner.join(timeout=30)
    assert (ended, (tmp_path / "done").is_file()) == ([0], True)


def test_both_streams_go_to_the_write_when_they_are_one_file(tmp_path: Path) -> None:
    out: list[str] = []
    err: list[str] = []
    run_relayed(
        "echo one; echo two >&2; echo three", tmp_path, out.append, err.append, pipes, together
    )
    assert ("".join(out), err) == ("one\ntwo\nthree\n", [])


def test_a_chunk_is_written_as_it_comes(tmp_path: Path) -> None:
    seen: list[str] = []

    def write(text: str) -> None:
        seen.append(text)
        assert not (tmp_path / "done").exists()

    run_relayed("echo first; sleep 1; touch done", tmp_path, write, str, pipes, apart)
    assert seen == ["first\n"]


def test_bytes_that_are_no_utf8_are_written_escaped(tmp_path: Path) -> None:
    out: list[str] = []
    run_relayed("printf 'a\\377b'", tmp_path, out.append, str, pipes, apart)
    assert "".join(out) == "a\\xffb"


def test_a_file_is_left_to_the_command_with_a_process_it_leaves_writing_there_later(
    tmp_path: Path,
) -> None:
    go, done = tmp_path / "go", tmp_path / "done"
    os.mkfifo(go)
    os.mkfifo(done)
    target = tmp_path / "out.txt"
    written: list[str] = []
    command = f"(trap '' PIPE; read ready < {go}; echo late; echo ended > {done}) & echo checked"
    saved = os.dup(1), os.dup(2)
    with target.open("wb") as file:
        os.dup2(file.fileno(), 1)
        os.dup2(file.fileno(), 2)
        try:
            status = run_relayed(command, tmp_path, written.append, written.append)
            go.write_text("go")
            done.read_text()
        finally:
            os.dup2(saved[0], 1)
            os.dup2(saved[1], 2)
            os.close(saved[0])
            os.close(saved[1])
    assert (status, written, target.read_text()) == (0, [], "checked\nlate\n")


def test_a_terminal_is_left_to_the_command_and_not_read(
    tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    written: list[str] = []
    run_relayed("echo checked; echo broken >&2", tmp_path, written.append, written.append, terminal)
    assert (written, capfd.readouterr()) == ([], ("checked\n", "broken\n"))


def test_the_call_returns_when_the_command_ends_not_when_a_process_it_left_ends(
    tmp_path: Path,
) -> None:
    out: list[str] = []
    ended: list[int] = []
    release = tmp_path / "release"
    command = f"(while [ ! -e {release} ]; do sleep 0.05; done) & echo before; echo mid >&2; true"

    def run() -> None:
        ended.append(run_relayed(command, tmp_path, out.append, out.append, pipes, apart))

    runner = threading.Thread(target=run, daemon=True)
    runner.start()
    runner.join(timeout=10)
    returned = not runner.is_alive()
    release.touch()
    runner.join(timeout=30)
    assert (returned, ended, sorted("".join(out).split())) == (True, [0], ["before", "mid"])


def test_a_large_output_that_ends_with_the_command_is_whole(tmp_path: Path) -> None:
    out: list[str] = []
    status = run_relayed("seq 1 300000", tmp_path, out.append, str, pipes, apart)
    assert (status, "".join(out)) == (0, "".join(f"{n}\n" for n in range(1, 300001)))


def test_a_large_output_before_the_end_is_whole_with_a_process_left_behind(tmp_path: Path) -> None:
    out: list[str] = []
    command = "(sleep 3 &); seq 1 300000"
    status = run_relayed(command, tmp_path, out.append, str, pipes, apart)
    assert (status, "".join(out)) == (0, "".join(f"{n}\n" for n in range(1, 300001)))
