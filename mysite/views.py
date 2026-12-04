import hmac
import json
import logging
import os

import requests
from django.conf import settings
from django.db import connection
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from bots.models import Capture
from bots.forms import InviteSignupForm

from thoughts.models import (
    Capture,
    RejectedInbound,
    SenderIdentity,
    TelegramUpdate,
)

logger = logging.getLogger(__name__)

def send_confirmation(chat_id, text):
    """Tell the sender it landed. A failure here must never break the webhook."""
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=5)
    except requests.RequestException as exc:
        logger.warning("Could not send confirmation to %s: %s", chat_id, exc)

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
    # --- 1. Did this actually come from Telegram? ---------------------
    expected = settings.TELEGRAM_WEBHOOK_SECRET
    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected or received != expected:
        logger.warning("Webhook rejected: missing or wrong secret")
        return JsonResponse({"ok": False}, status=403)

    # --- 2. Read the update -------------------------------------------
    try:
        update = json.loads(request.body)
    except json.JSONDecodeError:
        logger.warning("Webhook body was not JSON")
        return JsonResponse({"ok": True})

    update_id = update.get("update_id")
    message = update.get("message") or {}
    sender = message.get("from") or {}
    chat = message.get("chat") or {}
    text = message.get("text")
    telegram_user_id = sender.get("id")

    logger.info("Update received: id=%s from=%s", update_id, telegram_user_id)

    # --- 3. Text only, for now ----------------------------------------
    if not text or not telegram_user_id:
        logger.info("Ignoring non-text update id=%s", update_id)
        return JsonResponse({"ok": True})

    # --- 4. Everything that writes happens in one transaction ----------
    with transaction.atomic():
        # Telegram retries anything it thinks failed. Remember what we've seen.
        if update_id is not None:
            _, first_time = TelegramUpdate.objects.get_or_create(update_id=update_id)
            if not first_time:
                logger.info("Duplicate update id=%s ignored", update_id)
                return JsonResponse({"ok": True})

        # --- 5. Who is this? ------------------------------------------
        identity = (
            SenderIdentity.objects.select_related("user")
            .filter(telegram_user_id=telegram_user_id)
            .first()
        )
        if identity is None:
            RejectedInbound.objects.create(
                telegram_user_id=telegram_user_id,
                telegram_username=sender.get("username") or "",
                preview=text[:200],
            )
            logger.info("Unknown sender %s dropped", telegram_user_id)
            return JsonResponse({"ok": True})

        # --- 6. Store the thought -------------------------------------
        capture = Capture.objects.create(
            owner=identity.user,
            raw_text=text,
            source_channel="telegram",
        )
        logger.info("Stored capture %s for user %s", capture.id, identity.user_id)

    # Outside the transaction: the thought is already safe on disk.
    send_confirmation(chat.get("id") or telegram_user_id, "In the bin ✅")
    return JsonResponse({"ok": True})
