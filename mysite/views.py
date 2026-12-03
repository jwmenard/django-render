import hmac
import json
import logging
import os

import requests
from django.db import connection
from bots.models import MessageLog
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)


def get_bot_tokens():
    """Read tokens from environment variables at request time."""
    return {
        "bot1": os.environ.get("BOT_1_TOKEN", ""),
        "bot2": os.environ.get("BOT_2_TOKEN", ""),
        "bot3": os.environ.get("BOT_3_TOKEN", ""),
    }


def home(request):
    return HttpResponse("Django is running!")


def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
    return JsonResponse({"status": "ok", "db": row[0] == 1})

@csrf_exempt
@require_POST
def telegram_webhook(request, bot_name):
    # 1. Verify the request actually came from Telegram
    expected_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected_secret or not hmac.compare_digest(received_secret, expected_secret):
        return HttpResponse("Forbidden", status=403)

    # 2. Look up the token for this bot route
    token = get_bot_tokens().get(bot_name)
    if not token:
        return HttpResponse("Unknown bot", status=404)

    # 3. Parse Telegram's update JSON
    try:
        update = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponse("Invalid JSON", status=400)

    message = update.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    text = message.get("text")

    # Ignore non-text updates (stickers, joins, edits), but still return 200
    # so Telegram doesn't keep retrying them.
    if not chat_id or not text:
        return JsonResponse({"ok": True})

    # 4. Echo the message back using that specific bot's token
    try:
        sender = message.get("from") or {}
        MessageLog.objects.create(
            bot_name=bot_name,
            chat_id=chat_id,
            username=sender.get("username", ""),
            text=text,
        )
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": f"[{bot_name}] {text}"},
            timeout=5,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.exception("Failed to send Telegram reply for %s: %s", bot_name, exc)

    return JsonResponse({"ok": True})
