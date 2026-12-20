import pytest

from app.agent_runtime import ALLOWED_TRANSITIONS, InvalidRunTransition, transition
from app.agent_tools import ToolValidationError, invoke_tool, validate_tool_input


def test_math_add_is_deterministic_and_schema_validated():
    validated = validate_tool_input("math.add", {"a": 20, "b": 22})
    assert validated.model_dump() == {"a": 20, "b": 22}


@pytest.mark.asyncio
async def test_math_add_invocation_returns_structured_result():
    assert await invoke_tool("math.add", {"a": -2, "b": 5}) == {"sum": 3}


def test_unknown_tool_is_rejected():
    with pytest.raises(ToolValidationError):
        validate_tool_input("shell.exec", {"command": "whoami"})


def test_extra_tool_arguments_are_rejected():
    with pytest.raises(ToolValidationError):
        validate_tool_input("math.add", {"a": 1, "b": 2, "command": "id"})


def test_terminal_states_have_no_outgoing_transitions():
    assert ALLOWED_TRANSITIONS["completed"] == set()
    assert ALLOWED_TRANSITIONS["failed"] == set()
    assert ALLOWED_TRANSITIONS["cancelled"] == set()


@pytest.mark.asyncio
async def test_terminal_run_cannot_transition_again():
    class TerminalRun:
        status = "completed"

    with pytest.raises(InvalidRunTransition):
        await transition(None, TerminalRun(), "running", "invalid")
