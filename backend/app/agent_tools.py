"""Small allow-listed tool registry. No dynamic imports or host execution."""
from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError


class MathAddInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: int = Field(ge=-1_000_000_000, le=1_000_000_000)
    b: int = Field(ge=-1_000_000_000, le=1_000_000_000)


class MathAddOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sum: int


class ToolValidationError(ValueError):
    """Raised when a tool is unknown or its input does not match its contract."""


def _math_add(payload: BaseModel) -> MathAddOutput:
    if not isinstance(payload, MathAddInput):
        raise TypeError("math.add received an invalid validated payload")
    return MathAddOutput(sum=payload.a + payload.b)


ToolHandler = Callable[[BaseModel], BaseModel]
_REGISTRY: dict[str, tuple[type[BaseModel], ToolHandler]] = {
    "math.add": (MathAddInput, _math_add),
}


def validate_tool_input(name: str, raw_input: dict) -> BaseModel:
    entry = _REGISTRY.get(name)
    if entry is None:
        raise ToolValidationError("Tool is not registered.")
    schema, _ = entry
    try:
        return TypeAdapter(schema).validate_python(raw_input)
    except ValidationError as exc:
        raise ToolValidationError("Tool input does not match the registered schema.") from exc


async def invoke_tool(name: str, raw_input: dict) -> dict:
    entry = _REGISTRY.get(name)
    if entry is None:
        raise ToolValidationError("Tool is not registered.")
    _, handler = entry
    validated = validate_tool_input(name, raw_input)
    output = handler(validated)
    return output.model_dump(mode="json")
