import threading
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from app.bot import run_bot

app = FastAPI()

VERIFY_TOKEN = "botzinho2026"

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
    print(f">>> WhatsApp: {data}", flush=True)
    return {"status": "ok"}

def rodar_fastapi():
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    thread = threading.Thread(target=rodar_fastapi, daemon=True)
    thread.start()
    run_bot()