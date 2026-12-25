"""Agent loop: Claude keeps asking for tools until it can answer."""
import json

import anthropic
from anthropic.types import MessageParam, TextBlock, ToolParam
from app.core.settings import settings

client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


def get_habits() -> list[dict]:
    """Fake data for the spike."""
    return [{"name": "Morning walk", "target_frequency": "Daily", "streak_count": 0, "status": "active"}]


def get_medications() -> list[dict]:
    """Fake data for the spike."""
    return [{"medication_name": "Testamine", "dosage": "5 mg", "status": "active"}]


# Dispatch table: the name Claude asks for -> the Python function we run.
TOOL_FUNCTIONS = {
    "get_habits": get_habits,
    "get_medications": get_medications,
}

NO_ARGUMENTS = {"type": "object", "properties": {}, "required": []}

tools: list[ToolParam] = [
    {
        "name": "get_habits",
        "description": "Get the patient's tracked habits: name, target frequency, streak and status.",
        "input_schema": NO_ARGUMENTS,
    },
    {
        "name": "get_medications",
        "description": "Get the patient's medications: name, dosage and status.",
        "input_schema": NO_ARGUMENTS,
    },
]

# Safety limit: an agent that loops forever also spends money forever.
MAX_STEPS = 5

messages: list[MessageParam] = [
    {"role": "user", "content": "Give me a short overview of the patient's habits and medications."}
]

for step in range(1, MAX_STEPS + 1):
    response = client.messages.create(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=800,
        tools=tools,
        messages=messages,
    )
    messages.append({"role": "assistant", "content": response.content})
    print(f"step {step}: stop_reason={response.stop_reason}")

    if response.stop_reason != "tool_use":
        break  # Claude has its answer

    tool_results = []
    for block in response.content:
        if block.type == "tool_use":
            print(f"  Claude asked for: {block.name}")
            function = TOOL_FUNCTIONS[block.name]
            output = function()
            tool_results.append(
                {"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(output)}
            )
    messages.append({"role": "user", "content": tool_results})

if response.stop_reason == "tool_use":
    print("Stopped: reached MAX_STEPS without a final answer.")

answer = "".join(block.text for block in response.content if isinstance(block, TextBlock))
print("\nFINAL ANSWER:\n" + answer)