import json
import os
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp import types
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-1.5-flash")

VOCAB_FILE = "vocabulary.json"
app = Server("japanese-coach")

def load_vocab():
    if not os.path.exists(VOCAB_FILE):
        return {}
    with open(VOCAB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_vocab(data):
    with open(VOCAB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

@app.list_tools()
async def list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="lookup_word",
            description="Look up a Japanese word and get meaning, reading, JLPT level, example sentence, and a memory trick.",
            inputSchema={
                "type": "object",
                "properties": {
                    "word": {"type": "string", "description": "Japanese word to look up"}
                },
                "required": ["word"]
            }
        ),
        types.Tool(
            name="quiz_me",
            description="Quiz yourself on previously looked up words.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        types.Tool(
            name="get_history",
            description="See all words you have looked up so far.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if name == "lookup_word":
        word = arguments["word"]
        prompt = f"""You are a Japanese language teacher. For the word "{word}", provide:
1. Reading (hiragana/furigana)
2. Meaning in English
3. JLPT level (N5 to N1)
4. One example sentence with English translation
5. A fun memory trick to remember it

Keep it concise and beginner friendly."""

        response = model.generate_content(prompt)
        result = response.text

        vocab = load_vocab()
        if word not in vocab:
            vocab[word] = {"looked_up": 1}
        else:
            vocab[word]["looked_up"] += 1
        save_vocab(vocab)

        return [types.TextContent(type="text", text=result)]

    elif name == "quiz_me":
        vocab = load_vocab()
        if not vocab:
            return [types.TextContent(type="text", text="No words yet! Use lookup_word first.")]

        words = list(vocab.keys())
        prompt = f"""Create a short quiz for these Japanese words: {', '.join(words)}
Pick 3 random words and ask their meaning. Format as a simple Q&A quiz."""

        response = model.generate_content(prompt)
        return [types.TextContent(type="text", text=response.text)]

    elif name == "get_history":
        vocab = load_vocab()
        if not vocab:
            return [types.TextContent(type="text", text="No words looked up yet!")]

        result = "Your vocabulary history:\n\n"
        for word, data in vocab.items():
            result += f"• {word} — looked up {data['looked_up']} time(s)\n"
        return [types.TextContent(type="text", text=result)]

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())