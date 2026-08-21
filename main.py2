import threading
import uvicorn
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse, JSONResponse
import os
from app.bot import run_bot

app = FastAPI()

VERIFY_TOKEN = "botzinho2026"
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")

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
    data = await request.json()
    print(f">>> WhatsApp recebido: {data}", flush=True)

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

        print(f">>> WhatsApp de {from_number}: {msg_text}", flush=True)

        from app.ai import process_message
        import json
        from app.database import (add_tarefa, list_tarefas, complete_tarefa,
                                  add_gasto, list_gastos, add_lembrete, list_lembretes,
                                  add_nota, list_notas, apagar_nota,
                                  criar_habito, list_habitos, registrar_habito,
                                  get_streak, get_registros_semana, apagar_habito)

        user_id = int(from_number)
        response_str = process_message(user_id, msg_text)
        response = json.loads(response_str)
        action = response.get("action")
        reply = response.get("message") or "Ok!"
        data_resp = response.get("data", {})

        if action == "add_task":
            from datetime import datetime
            prazo = None
            if data_resp.get("prazo"):
                prazo = datetime.strptime(data_resp["prazo"], "%Y-%m-%d %H:%M")
            add_tarefa(data_resp.get("descricao", msg_text), data_resp.get("categoria", "pessoal"), prazo)

        elif action == "list_tasks":
            tarefas = list_tarefas(data_resp.get("categoria"))
            if tarefas:
                linhas = [f"{t.id}. [{t.categoria}] {t.descricao}" for t in tarefas]
                reply = "Suas tarefas:\n" + "\n".join(linhas)
            else:
                reply = "Nenhuma tarefa aberta!"

        elif action == "add_expense":
            from datetime import datetime
            valor = float(data_resp.get("valor", 0))
            if valor > 0:
                data_gasto = None
                if data_resp.get("data_gasto"):
                    data_gasto = datetime.strptime(data_resp["data_gasto"], "%Y-%m-%d")
                add_gasto(data_resp.get("descricao", msg_text), valor, data_resp.get("categoria", "outros"), data_gasto)

        elif action == "list_expenses":
            from datetime import datetime
            data_inicio = None
            data_fim = None
            if data_resp.get("data_inicio"):
                data_inicio = datetime.strptime(data_resp["data_inicio"], "%Y-%m-%d")
            if data_resp.get("data_fim"):
                data_fim = datetime.strptime(data_resp["data_fim"], "%Y-%m-%d")
            total, gastos = list_gastos(data_inicio, data_fim)
            if gastos:
                lista = "\n".join([f"- {g.descricao}: R${g.valor:.2f} ({g.categoria})" for g in gastos])
                reply = f"Gastos:\n{lista}\n\nTotal: R${total:.2f}"
            else:
                reply = "Nenhum gasto encontrado!"

        elif action == "add_note":
            add_nota(user_id, data_resp.get("conteudo", msg_text), data_resp.get("tags"))
            reply = "📝 Nota salva!"

        elif action == "list_notes":
            notas = list_notas(user_id, data_resp.get("tag"))
            if notas:
                lista = "\n".join([f"{n.id}. {n.conteudo[:50]}" for n in notas])
                reply = f"📝 Notas:\n{lista}"
            else:
                reply = "Nenhuma nota encontrada!"

        elif action == "create_habit":
            criar_habito(user_id, data_resp.get("nome", msg_text))
            reply = f"✅ Hábito '{data_resp.get('nome')}' criado!"

        elif action == "log_habit":
            nome = data_resp.get("nome", "")
            habitos = list_habitos(user_id)
            for h in habitos:
                if nome.lower() in h.nome.lower():
                    registrar_habito(user_id, h.id)
                    streak = get_streak(user_id, h.id)
                    reply = f"✅ '{h.nome}' registrado! 🔥 Streak: {streak} dias"
                    break

        elif action == "list_habits":
            habitos = list_habitos(user_id)
            if habitos:
                linhas = []
                for h in habitos:
                    streak = get_streak(user_id, h.id)
                    linhas.append(f"• {h.nome}: 🔥 {streak} dias")
                reply = "💪 Hábitos:\n" + "\n".join(linhas)
            else:
                reply = "Nenhum hábito cadastrado."

        elif action == "resumo_matinal":
            from app.scheduler import enviar_resumo_matinal
            await enviar_resumo_matinal()
            reply = "Resumo enviado!"

        await enviar_whatsapp(from_number, reply)

    except Exception as e:
        print(f">>> ERRO WhatsApp: {e}", flush=True)

    return JSONResponse({"status": "ok"})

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

if __name__ == "__main__":
    thread = threading.Thread(target=rodar_fastapi, daemon=True)
    thread.start()
    run_bot()

    from app.models import Base, engine
