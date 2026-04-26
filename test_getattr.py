class MockMsg:
    def __init__(self):
        self.content = "hello"
        self.thinking = None
msg = MockMsg()
thought = getattr(msg, "thought", getattr(msg, "thinking", ""))
print(f"thought: {repr(thought)}, bool: {bool(thought)}")
