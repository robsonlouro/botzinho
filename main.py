import threading
import hashlib
import hmac
import uvicorn
import httpx
import json
import re
from datetime import datetime, timedelta
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse, JSONResponse
from telegram import Update
import os
from app.bot import create_application, run_bot, processar_action
from app.scheduler import init_scheduler
from app.ai import process_message, gerar_ajuda
from app.migrate import migrate
from app.core.context import UserContext
from app.core.access import AccessPolicy
from app.core.confirmations import ConfirmationStore
from app.services.users import UserService
from app.mobile_api import router as mobile_router
from dotenv import load_dotenv

load_dotenv()
migrate()

app = FastAPI()
app.include_router(mobile_router)

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET")
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")
TELEGRAM_WEBHOOK_URL = os.getenv("TELEGRAM_WEBHOOK_URL")
TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET")

confirmation_store = ConfirmationStore()
# só estes números são atendidos no WhatsApp (vírgula entre eles, com DDI: 5511999990000); vazio = ninguém
whatsapp_access = AccessPolicy.from_environment("AUTHORIZED_WHATSAPP_NUMBERS")
user_service = UserService()
telegram_app = None


@app.get("/healthz")
async def healthz():
    return JSONResponse({"status": "ok"})


@app.post("/webhook/telegram")
async def receber_telegram(request: Request):
    if telegram_app is None or not TELEGRAM_WEBHOOK_SECRET:
        return JSONResponse({"error": "telegram webhook nao configurado"}, status_code=503)
    if request.headers.get("x-telegram-bot-api-secret-token") != TELEGRAM_WEBHOOK_SECRET:
        return JSONResponse({"error": "assinatura invalida"}, status_code=401)
    try:
        data = await request.json()
        update = Update.de_json(data, telegram_app.bot)
        await telegram_app.update_queue.put(update)
    except Exception:
        return JSONResponse({"error": "payload invalido"}, status_code=400)
    return JSONResponse({"status": "ok"})

@app.get("/webhook/whatsapp")
async def verificar_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(content=challenge)
    return PlainTextResponse(content="Token inválido", status_code=403)

@app.post("/webhook/whatsapp")
async def receber_mensagem(request: Request):
    raw_body = await request.body()
    if not WHATSAPP_APP_SECRET:
        print(">>> WHATSAPP_APP_SECRET nao configurado; webhook rejeitado", flush=True)
        return JSONResponse({"error": "webhook nao configurado"}, status_code=503)
    signature = request.headers.get("x-hub-signature-256", "")
    expected = "sha256=" + hmac.new(
        WHATSAPP_APP_SECRET.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, expected):
        return JSONResponse({"error": "assinatura invalida"}, status_code=401)
    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError:
        return JSONResponse({"error": "payload invalido"}, status_code=400)

    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        if "messages" not in value:
            return JSONResponse({"status": "ok"})

        message = value["messages"][0]
        from_number = message["from"]
        msg_text = message.get("text", {}).get("body", "")

        if not msg_text:
            return JSONResponse({"status": "ok"})

        user_id = int(from_number)
        if not whatsapp_access.allows(user_id):
            print(">>> WhatsApp: número fora da lista autorizada; ignorado", flush=True)
            return JSONResponse({"status": "ok"})

        print(">>> Mensagem WhatsApp recebida", flush=True)

        user_context = UserContext(
            user_id=user_id,
            channel="whatsapp",
            external_user_id=from_number,
        )

        from app.ai import client as ai_client
        user_service.ensure_profile(user_context, from_number)

        # Confirmacao pendente
        if confirmation_store.has(user_context):
            check = ai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "Voce deve identificar se o usuario esta CONFIRMANDO ou CANCELANDO uma acao. Palavras como sim, pode, apaga, confirmo, vai, bora, ok, claro = confirmou: true. Palavras como nao, cancela, para, esquece = confirmou: false. Responda APENAS com JSON: {\"confirmou\": true} ou {\"confirmou\": false}"},
                    {"role": "user", "content": msg_text}
                ],
                response_format={"type": "json_object"}
            )
            resultado = json.loads(check.choices[0].message.content)
            if resultado.get("confirmou"):
                pending = confirmation_store.pop(user_context)
                reply = await processar_delete_wa(user_id, pending["action"], pending["data"])
            else:
                confirmation_store.clear(user_context)
                reply = "Cancelado. Nenhum dado foi apagado."
            await enviar_whatsapp(from_number, reply)
            return JSONResponse({"status": "ok"})

        response_str = process_message(user_id, msg_text, nome="CecilIA")
        reply, pending = await processar_action(user_id, msg_text, response_str, canal="whatsapp")

        if pending:
            confirmation_store.set(user_context, pending["action"], pending["data"])

        await enviar_whatsapp(from_number, reply)

    except Exception as e:
        print(f">>> ERRO WhatsApp: {e}", flush=True)

    return JSONResponse({"status": "ok"})

async def processar_delete_wa(user_id, action, data):
    from app.database import (apagar_todos_gastos, apagar_gastos_filtrado,
                               apagar_todos_lembretes, apagar_lembretes_filtrado,
                               apagar_nota, list_notas, apagar_todas_notas,
                               apagar_habito, apagar_lista)
    try:
        if action == "delete_all_expenses":
            apagar_todos_gastos(user_id)
            return "Todos os gastos foram apagados."
        elif action == "delete_all_reminders":
            apagar_todos_lembretes(user_id)
            return "Todos os lembretes foram apagados."
        elif action == "delete_all_notes":
            apagar_todas_notas(user_id)
            return "Todas as notas foram apagadas. ✅"
        elif action == "delete_note":
            nota_id = data.get("id")
            if not nota_id:
                notas = list_notas(user_id)
                if notas:
                    nota_id = notas[0].id
            if nota_id:
                apagar_nota(int(nota_id), user_id)
                return f"Nota {nota_id} apagada. ✅"
        elif action == "delete_habit":
            apagar_habito(user_id, data.get("id"))
            return f"Hábito apagado. ✅"
        elif action == "delete_list":
            apagar_lista(user_id, data.get("lista_id"))
            return f"Lista apagada. ✅"
    except Exception as e:
        print(f">>> ERRO delete WA: {e}", flush=True)
        return "Erro ao apagar."

async def enviar_whatsapp(to: str, message: str):
    url = f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": message}
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json=payload, headers=headers)
        print(f">>> WhatsApp enviado: {resp.status_code} {resp.text}", flush=True)

def rodar_fastapi():
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)


@app.on_event("startup")
async def iniciar_telegram_webhook():
    global telegram_app
    if not TELEGRAM_WEBHOOK_URL:
        return
    if not TELEGRAM_WEBHOOK_SECRET:
        raise RuntimeError("TELEGRAM_WEBHOOK_SECRET nao configurado")
    telegram_app = create_application()
    await telegram_app.initialize()
    await telegram_app.start()
    await init_scheduler(telegram_app)
    webhook_url = TELEGRAM_WEBHOOK_URL.rstrip("/") + "/webhook/telegram"
    await telegram_app.bot.set_webhook(
        url=webhook_url,
        secret_token=TELEGRAM_WEBHOOK_SECRET,
        allowed_updates=Update.ALL_TYPES,
    )


@app.on_event("shutdown")
async def encerrar_telegram_webhook():
    if telegram_app is not None:
        await telegram_app.stop()
        await telegram_app.shutdown()


if __name__ == "__main__":
    if TELEGRAM_WEBHOOK_URL:
        port = int(os.getenv("PORT", 8000))
        uvicorn.run(app, host="0.0.0.0", port=port)
    else:
        thread = threading.Thread(target=rodar_fastapi, daemon=True)
        thread.start()
        run_bot()
