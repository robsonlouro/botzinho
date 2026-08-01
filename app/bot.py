import json
import logging
import re
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import os
from dotenv import load_dotenv
from app.ai import process_message
from app.database import (add_tarefa, list_tarefas, complete_tarefa,
                          add_gasto, list_gastos, add_lembrete, list_lembretes,
                          apagar_todos_lembretes, apagar_todos_gastos,
                          apagar_gastos_filtrado, apagar_lembretes_filtrado)
from app.scheduler import init_scheduler, agendar_lembrete

load_dotenv()

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

# Armazena confirmacoes pendentes por usuario
pending_confirmations = {}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user_id = update.message.from_user.id
    user_message = update.message.text.strip()

    # Verifica se ha confirmacao pendente
    if user_id in pending_confirmations:
        resposta = user_message.lower()
        if resposta in ["sim", "s", "yes", "confirmar", "confirma"]:
            pending = pending_confirmations.pop(user_id)
            await executar_delete(update, user_id, pending["action"], pending["data"])
        else:
            pending_confirmations.pop(user_id)
            await update.message.reply_text("Cancelado. Nenhum dado foi apagado.")
        return

    try:
        response_str = process_message(user_id, user_message)
        print(f">>> AI JSON: {response_str}", flush=True)
        response = json.loads(response_str)
        action = response.get("action")
        message = response.get("message") or "OK!"
        data = response.get("data", {})

        if action == "add_task":
            prazo = None
            if data.get("prazo"):
                prazo = datetime.strptime(data["prazo"], "%Y-%m-%d %H:%M")
            add_tarefa(data.get("descricao", user_message), data.get("categoria", "pessoal"), prazo)
            if data.get("lembrete_em"):
                lembrete_em = datetime.strptime(data["lembrete_em"], "%Y-%m-%d %H:%M")
                descricao_lembrete = f"Prazo se aproximando: {data.get('descricao', user_message)}"
                lembrete_id = add_lembrete(user_id, descricao_lembrete, lembrete_em)
                agendar_lembrete(user_id, descricao_lembrete, lembrete_em, lembrete_id)
                message += f"\n🔔 Lembrete criado para {lembrete_em.strftime('%d/%m às %H:%M')}"

        elif action == "list_tasks":
            tarefas = list_tarefas(data.get("categoria"))
            if tarefas:
                linhas = []
                for t in tarefas:
                    linha = f"{t.id}. [{t.categoria}] {t.descricao}"
                    if t.prazo:
                        linha += f" — prazo: {t.prazo.strftime('%d/%m às %H:%M')}"
                    linhas.append(linha)
                message = "Suas tarefas:\n" + "\n".join(linhas)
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
                else:
                    msg_lower = user_message.lower()
                    if "ontem" in msg_lower:
                        data_gasto = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
                    else:
                        dias_semana = {
                            "segunda": 0, "terca": 1, "terça": 1,
                            "quarta": 2, "quinta": 3, "sexta": 4,
                            "sabado": 5, "sábado": 5, "domingo": 6
                        }
                        for nome, num in dias_semana.items():
                            if nome in msg_lower and "passad" in msg_lower:
                                hoje_num = datetime.now().weekday()
                                dias_atras = (hoje_num - num) % 7
                                if dias_atras == 0:
                                    dias_atras = 7
                                data_gasto = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=dias_atras)
                                break
                        if data_gasto is None:
                            match = re.search(r'(\d{1,2})/(\d{1,2})(?:/(\d{4}))?', user_message)
                            if match:
                                dia = int(match.group(1))
                                mes = int(match.group(2))
                                ano = int(match.group(3)) if match.group(3) else datetime.now().year
                                try:
                                    data_gasto = datetime(ano, mes, dia)
                                except ValueError:
                                    pass
                print(f">>> data_gasto: {data_gasto}", flush=True)
                add_gasto(data.get("descricao", user_message), valor, data.get("categoria", "outros"), data_gasto)
            else:
                message = "Nao consegui identificar o valor. Pode repetir?"

        elif action == "add_reminder":
            descricao = data.get("descricao", user_message)
            data_hora_str = data.get("data_hora")
            recorrente = data.get("recorrente", False)
            frequencia = data.get("frequencia")
            if data_hora_str:
                data_hora = datetime.strptime(data_hora_str, "%Y-%m-%d %H:%M")
                lembrete_id = add_lembrete(user_id, descricao, data_hora, recorrente, frequencia)
                agendar_lembrete(user_id, descricao, data_hora, lembrete_id, recorrente, frequencia)
            else:
                message = "Nao consegui identificar a data/hora. Pode repetir?"

        elif action == "list_reminders":
            lembretes = list_lembretes(user_id)
            if lembretes:
                lista = "\n".join([f"{l.id}. {l.descricao} - {l.data_hora.strftime('%d/%m %H:%M')}" + (" 🔁" if l.recorrente else "") for l in lembretes])
                message = f"🔔 Lembretes:\n{lista}"
            else:
                message = "Nenhum lembrete ativo!"

        elif action == "confirm_delete":
            pending_action = data.get("pending_action")
            pending_data = data.get("pending_data", {})
            summary = data.get("summary", "esses dados")
            pending_confirmations[user_id] = {"action": pending_action, "data": pending_data}
            message = f"⚠️ Tem certeza que deseja apagar {summary}?\nResponda sim ou não."

        elif action == "delete_all_expenses":
            pending_confirmations[user_id] = {"action": "delete_all_expenses", "data": {}}
            message = "⚠️ Tem certeza que deseja apagar TODOS os gastos?\nResponda sim ou não."

        elif action == "delete_expenses_filter":
            pending_confirmations[user_id] = {"action": "delete_expenses_filter", "data": data}
            parts = []
            if data.get("descricao"):
                parts.append(f"nome '{data['descricao']}'")
            if data.get("categoria"):
                parts.append(f"categoria '{data['categoria']}'")
            if data.get("data_inicio"):
                parts.append(f"a partir de {data['data_inicio']}")
            if data.get("data_fim"):
                parts.append(f"até {data['data_fim']}")
            filtros = ", ".join(parts) if parts else "sem filtro"
            message = f"⚠️ Tem certeza que deseja apagar gastos com {filtros}?\nResponda sim ou não."

        elif action == "delete_all_reminders":
            pending_confirmations[user_id] = {"action": "delete_all_reminders", "data": {}}
            message = "⚠️ Tem certeza que deseja apagar TODOS os lembretes?\nResponda sim ou não."

        elif action == "delete_reminder_filter":
            pending_confirmations[user_id] = {"action": "delete_reminder_filter", "data": data}
            parts = []
            if data.get("descricao"):
                parts.append(f"nome '{data['descricao']}'")
            if data.get("data_inicio"):
                parts.append(f"a partir de {data['data_inicio']}")
            if data.get("data_fim"):
                parts.append(f"até {data['data_fim']}")
            filtros = ", ".join(parts) if parts else "sem filtro"
            message = f"⚠️ Tem certeza que deseja apagar lembretes com {filtros}?\nResponda sim ou não."

        elif action == "list_expenses":
            data_inicio = None
            data_fim = None
            if data.get("data_inicio"):
                data_inicio = datetime.strptime(data["data_inicio"], "%Y-%m-%d")
            if data.get("data_fim"):
                data_fim = datetime.strptime(data["data_fim"], "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            total, gastos = list_gastos(data_inicio, data_fim)
            if gastos:
                lista = "\n".join([f"- {g.descricao}: R${g.valor:.2f} ({g.categoria}) [{g.criado_em.strftime('%d/%m')}]" for g in gastos])
                message = f"Gastos:\n{lista}\n\nTotal: R${total:.2f}"
            else:
                message = "Nenhum gasto encontrado nesse periodo!"

    except Exception as e:
        message = "Ocorreu um erro, tente novamente."
        print(f">>> ERRO: {e}", flush=True)

    await update.message.reply_text(message)

async def executar_delete(update, user_id, action, data):
    try:
        if action == "delete_all_expenses":
            apagar_todos_gastos()
            await update.message.reply_text("Todos os gastos foram apagados.")

        elif action == "delete_expenses_filter":
            data_inicio = datetime.strptime(data["data_inicio"], "%Y-%m-%d") if data.get("data_inicio") else None
            data_fim = datetime.strptime(data["data_fim"], "%Y-%m-%d").replace(hour=23, minute=59, second=59) if data.get("data_fim") else None
            total = apagar_gastos_filtrado(data_inicio, data_fim, data.get("categoria"), data.get("descricao"))
            await update.message.reply_text(f"{total} gasto(s) apagado(s).")

        elif action == "delete_all_reminders":
            apagar_todos_lembretes(user_id)
            await update.message.reply_text("Todos os lembretes foram apagados.")

        elif action == "delete_reminder_filter":
            data_inicio = datetime.strptime(data["data_inicio"], "%Y-%m-%d") if data.get("data_inicio") else None
            data_fim = datetime.strptime(data["data_fim"], "%Y-%m-%d").replace(hour=23, minute=59, second=59) if data.get("data_fim") else None
            total = apagar_lembretes_filtrado(user_id, data_inicio, data_fim, data.get("descricao"))
            await update.message.reply_text(f"{total} lembrete(s) apagado(s).")

    except Exception as e:
        await update.message.reply_text("Erro ao apagar. Tente novamente.")
        print(f">>> ERRO delete: {e}", flush=True)

def run_bot():
    token = os.getenv("TELEGRAM_TOKEN")
    app = Application.builder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.post_init = lambda a: init_scheduler(a)
    print("Botzinho rodando...")
    app.run_polling()