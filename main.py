import logging
import traceback

try:
    import truststore
    truststore.inject_into_ssl()
except (ImportError, Exception):
    pass

import httpx
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from config import TELEGRAM_TOKEN, OLLAMA_URL, OLLAMA_MODEL, SYSTEM_PROMPT
from memory import load_history, save_history, clear_history, add_memo, get_memos

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def call_ollama(history: list) -> str:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "messages": messages, "stream": False},
        )
        resp.raise_for_status()
        return resp.json()["message"]["content"]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "안녕하세요! 에디슬라의 AI 비서입니다.\n"
        "무엇이든 물어보세요.\n\n"
        "/start - 봇 시작\n"
        "/clear - 대화 초기화\n"
        "/memo [내용] - 메모 저장\n"
        "/list - 메모 목록\n"
        "/status - Ollama 연결 확인"
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    clear_history(update.effective_chat.id)
    await update.message.reply_text("대화 기록이 초기화되었습니다.")


async def memo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    content = " ".join(context.args)
    if not content:
        await update.message.reply_text("사용법: /memo [저장할 내용]")
        return
    memo_id = add_memo(content)
    await update.message.reply_text(f"메모 #{memo_id} 저장 완료:\n{content}")


async def list_memos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    memos = get_memos()
    if not memos:
        await update.message.reply_text("저장된 메모가 없습니다.")
        return
    text = "\n".join(f"#{m['id']} [{m['time']}]\n{m['content']}" for m in memos[-10:])
    await update.message.reply_text(f"최근 메모 목록:\n\n{text}")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(OLLAMA_URL.replace("/api/chat", "/api/tags"))
            resp.raise_for_status()
        history = load_history(update.effective_chat.id)
        turns = len(history) // 2
        memos = get_memos()
        await update.message.reply_text(
            f"Ollama 연결 정상\n"
            f"모델: {OLLAMA_MODEL}\n"
            f"대화 기록: {turns}턴\n"
            f"저장된 메모: {len(memos)}개"
        )
    except Exception as e:
        await update.message.reply_text(f"Ollama 연결 실패:\n{e}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_text = update.message.text

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    history = load_history(chat_id)
    history.append({"role": "user", "content": user_text})

    try:
        reply = await call_ollama(history)
    except httpx.ConnectError:
        await update.message.reply_text(
            f"Ollama 서버 연결 불가\n주소: {OLLAMA_URL}"
        )
        return
    except httpx.TimeoutException:
        await update.message.reply_text("응답 시간 초과. 다시 시도해주세요.")
        return
    except Exception as e:
        logger.error("Ollama 오류: %s", e)
        await update.message.reply_text(f"오류 발생:\n{type(e).__name__}: {e}")
        return

    history.append({"role": "assistant", "content": reply})
    save_history(chat_id, history)
    await update.message.reply_text(reply)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("처리되지 않은 예외:", exc_info=context.error)
    tb = "".join(traceback.format_exception(None, context.error, context.error.__traceback__))
    logger.error(tb)

    if update and isinstance(update, Update) and update.effective_chat:
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"시스템 오류 발생:\n{type(context.error).__name__}: {context.error}"
            )
        except Exception:
            pass


def main() -> None:
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(CommandHandler("memo", memo))
    app.add_handler(CommandHandler("list", list_memos))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    logger.info("봇 시작됨 - 모델: %s", OLLAMA_MODEL)
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
        close_loop=False,
        stop_signals=[],
    )


if __name__ == "__main__":
    main()
