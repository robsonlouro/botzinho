import json
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import os
from dotenv import load_dotenv
from app.ai import process_message
from app.database import add_tarefa, list_tarefas, complete_tarefa, add_gasto, list_gastos

load_dotenv()

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user_id = update.message.from_user.id
    user_message = update.message.text

    try:
        response_str = process_message(user_id, user_message)
        response = json.loads(response_str)
        action = response.get("action")
        message = response.get("message", "Nao entendi, pode repetir?")
        data = response.get("data", {})

        if action == "add_task":
            add_tarefa(data.get("descricao", user_message), data.get("categoria", "pessoal"))

        elif action == "list_tasks":
            tarefas = list_tarefas(data.get("categoria"))
            if tarefas:
                lista = "\n".join([f"{t.id}. [{t.categoria}] {t.descricao}" for t in tarefas])
                message = f"Suas tarefas:\n{lista}"
            else:
                message = "Nenhuma tarefa aberta!"

        elif action == "complete_task":
            tarefa_id = data.get("id")
            if tarefa_id:
                complete_tarefa(int(tarefa_id))

        elif action == "add_expense":
            valor = float(data.get("valor", 0))
            if valor > 0:
                data_gasto = None
                if data.get("data_gasto"):
                    data_gasto = datetime.strptime(data["data_gasto"], "%Y-%m-%d")
                add_gasto(data.get("descricao", user_message), valor, data.get("categoria", "outros"), data_gasto)
            else:
                message = "Nao consegui identificar o valor. Pode repetir?"

        elif action == "list_expenses":
            data_inicio = None
            data_fim = None
            if data.get("data_inicio"):
                data_inicio = datetime.strptime(data["data_inicio"], "%Y-%m-%d")
            if data.get("data_fim"):
                data_fim = datetime.strptime(data["data_fim"], "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            total, gastos = list_gastos(data_inicio, data_fim)
            if gastos:
                lista = "\n".join([f"- {g.descricao}: R${g.valor:.2f} ({g.categoria})" for g in gastos])
                message = f"Gastos:\n{lista}\n\nTotal: R${total:.2f}"
            else:
                message = "Nenhum gasto encontrado nesse periodo!"

    except Exception as e:
        message = "Ocorreu um erro, tente novamente."
        logging.error(f"Erro: {e}")

    await update.message.reply_text(message)

def run_bot():
    token = os.getenv("TELEGRAM_TOKEN")
    app = Application.builder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Botzinho rodando...")
    app.run_polling()
