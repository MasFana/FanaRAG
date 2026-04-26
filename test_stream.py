import ollama

client = ollama.Client(host="http://localhost:11434")
try:
    for chunk in client.chat(
        model="tripolskypetr/qwen3.5-uncensored-aggressive:4b", 
        messages=[{"role": "user", "content": "Hello! Explain how RAG works in 2 sentences."}], 
        stream=True
    ):
        msg = chunk.get("message", {})
        thought = msg.get("thought", "") or getattr(msg, "thought", "")
        content = msg.get("content", "") or getattr(msg, "content", "")
        print(f"thought: {repr(thought)}, content: {repr(content)}")
except Exception as e:
    print(f"Error: {e}")
