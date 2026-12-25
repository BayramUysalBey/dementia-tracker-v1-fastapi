"""Agent spike: does Claude decide by itself to call a tool?"""
import anthropic
from app.core.settings import settings
import json
from anthropic.types import ToolParam

client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

tools: list[ToolParam] = [
    {
        "name": "get_habits",
        "description": "Get the patient's tracked habits: name, target frequency, streak and status.",
        "input_schema": {"type": "object", "properties": {}, "required": []},
    }
]

response = client.messages.create(
    model=settings.ANTHROPIC_MODEL,
    max_tokens=500,
    tools=tools,
    messages=[{"role": "user", "content": "Is the patient keeping up with their habits?"}],
)

print("stop_reason:", response.stop_reason)
for block in response.content:
    print(block)

# The model keeps no conversation memory between calls: every messages.create
# starts from zero. So the second call must resend the whole conversation:
# the question, Claude's tool request, and the tool result.
# Like JWT: stateless, so everything needed travels with each request.


def get_habits() -> list[dict]:
    """Fake data for the spike. Later this becomes SummaryService.get_habits."""
    return [{"name": "Morning walk", "target_frequency": "Daily", "streak_count": 0, "status": "active"}]

tool_use = next(block for block in response.content if block.type == "tool_use")
result = get_habits()  # YOUR code runs the tool, not Claude

second = client.messages.create(
    model=settings.ANTHROPIC_MODEL,
    max_tokens=500,
    tools=tools,
    messages=[
        {"role": "user", "content": "Is the patient keeping up with their habits?"},
        {"role": "assistant", "content": response.content},  # Claude's tool request, sent back
        {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": tool_use.id, "content": json.dumps(result)},
        ]},
    ],
)

print("second stop_reason:", second.stop_reason)
for block in second.content:
    print(block)

# Stateless does not mean nothing is stored: storage follows the provider's
# retention policy (standard API retention: up to 30 days, longer if flagged for
# a policy violation; none with zero data retention). What I control is what I
# send: name and id fields never leave my system, though free-text notes can
# still contain names a caregiver typed.