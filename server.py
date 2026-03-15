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