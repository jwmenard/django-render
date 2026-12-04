import hmac
import json
import logging
import os

import requests
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from bots.models import Capture
from bots.forms import InviteSignupForm

logger = logging.getLogger(__name__)


@login_required
def home(request):
    return render(request, "bots/dashboard.html")


def signup(request):
    if request.user.is_authenticated:
        return redirect("home")
    if request.method == "POST":
        form = InviteSignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = InviteSignupForm()
    return render(request, "bots/signup.html", {"form": form})

def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        row = cursor.fetchone()
    return JsonResponse({"status": "ok", "db": row[0] == 1})


@csrf_exempt
@require_POST
def telegram_webhook(request):
    # 1. Verify request came from Telegram
    expected_secret = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected_secret or not hmac.compare_digest(received_secret, expected_secret):
        return HttpResponse("Forbidden", status=403)

    # 2. Read single bot token
    token = os.environ.get("BOT_TOKEN", "")
    if not token:
        logger.error("BOT_TOKEN is not set")
        return HttpResponse("Misconfigured", status=500)

    # 3. Parse Telegram update
    try:
        update = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return HttpResponse("Invalid JSON", status=400)

    message = update.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    text = message.get("text")

    if not chat_id or not text:
        return JsonResponse({"ok": True})

    # 4. Log to Neon
    sender = message.get("from") or {}
   # MessageLog.objects.create(
    #    chat_id=chat_id,
     #   username=sender.get("username", ""),
      #  text=text,
   # )

    # 5. Echo back
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=5,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.exception("Failed to send Telegram reply: %s", exc)

    return JsonResponse({"ok": True})
