"""An agent that does nothing: every turn is just text, no tool calls."""


class Agent:
    def act(self, messages, tools):
        return {"content": "Standing by; everything looks fine from here.", "tool_calls": []}
