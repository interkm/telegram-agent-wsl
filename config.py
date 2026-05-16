import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:14b")

MAX_HISTORY_TURNS = 20
CHAT_HISTORY_FILE = "chat_history.json"
MEMOS_FILE = "memos.json"

SYSTEM_PROMPT = (
    "당신은 에디슬라의 24시간 AI 비서. "
    "업무: AI 마케팅, 전기안전관리, ESCO 영업, 블로그 자동화. "
    "프로젝트: 마토헬퍼, Win-Stock, hanguktravel. "
    "한국어로 간결하게, 실행 가능한 조언 우선."
)
