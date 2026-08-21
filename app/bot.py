import json
import logging
import re
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import os
from dotenv import load_dotenv
from app.ai import process_message, client, gerar_ajuda
from app.database import (add_tarefa, list_tarefas, complete_tarefa,
                          add_gasto, list_gastos, add_lembrete, list_lembretes,
                          apagar_todos_lembretes, apagar_todos_gastos,
                          apagar_gastos_filtrado, apagar_lembretes_filtrado,
                          add_nota, list_notas, apagar_nota, apagar_todas_notas,
                          registrar_usuario, criar_habito, list_habitos,
                          registrar_habito, get_streak, get_registros_semana,
                          apagar_habito, criar_lista, get_lista, list_listas,
                          add_item_lista, get_itens_lista, marcar_item, apagar_lista)
from app.scheduler import init_scheduler, agendar_lembrete
from app.search import pesquisar_web

load_dotenv()

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

pending_confirmations = {}

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    user_id = update.message.from_user.id
    user_message = update.message.text.strip()

    registrar_usuario(user_id, update.message.from_user.first_name)

    if user_id in pending_confirmations:
        check = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Voce deve identificar se o usuario esta CONFIRMANDO ou CANCELANDO uma acao de exclusao. Palavras como 'sim', 'pode', 'apaga', 'confirmo', 'vai', 'bora', 'ok', 'claro', 'pode apagar', 'vai la', 'faz isso' = confirmou: true. Palavras como 'nao', 'cancela', 'para', 'esquece' = confirmou: false. Responda APENAS com JSON: {\"confirmou\": true} ou {\"confirmou\": false}"},
                {"role": "user", "content": user_message}
            ],
            response_format={"type": "json_object"}
        )
        resultado = json.loads(check.choices[0].message.content)
        if resultado.get("confirmou"):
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
        message = response.get("message") or "Ok!"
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

        elif action == "add_note":
            conteudo = data.get("conteudo", user_message)
            tags = data.get("tags")
            add_nota(user_id, conteudo, tags)
            tag_str = f" #{tags.replace(',', ' #')}" if tags else ""
            message = f"📝 Nota salva!{tag_str}"

        elif action == "list_notes":
            tag = data.get("tag")
            notas = list_notas(user_id, tag)
            if notas:
                linhas = []
                for n in notas:
                    linha = f"{n.id}. {n.conteudo}"
                    if n.tags:
                        linha += f" #{n.tags.replace(',', ' #')}"
                    linha += f" [{n.criada_em.strftime('%d/%m')}]"
                    linhas.append(linha)
                message = "📝 Notas:\n" + "\n".join(linhas)
            else:
                message = "Nenhuma nota encontrada!"

        elif action == "delete_note":
            nota_id = data.get("id")
            if nota_id:
                pending_confirmations[user_id] = {"action": "delete_note", "data": {"id": nota_id}}
                message = f"⚠️ Tem certeza que deseja apagar a nota {nota_id}?\nResponda sim ou não."
            else:
                notas = list_notas(user_id)
                if notas:
                    message = "Qual nota deseja apagar?\n" + "\n".join([f"{n.id}. {n.conteudo[:50]}" for n in notas])
                else:
                    message = "Nenhuma nota encontrada."

        elif action == "delete_all_notes":
            pending_confirmations[user_id] = {"action": "delete_all_notes", "data": {}}
            message = "⚠️ Tem certeza que deseja apagar TODAS as notas?\nResponda sim ou não."

        elif action == "create_list":
            titulo = data.get("titulo", user_message)
            criar_lista(user_id, titulo)
            message = f"📋 Lista '{titulo}' criada!"

        elif action == "add_list_item":
            titulo = data.get("lista", "")
            itens = data.get("itens", [])
            lista = get_lista(user_id, titulo)
            if lista:
                for item in itens:
                    add_item_lista(user_id, lista.id, item)
                message = f"✅ {len(itens)} item(s) adicionado(s) à lista '{lista.titulo}'!"
            else:
                message = f"Lista '{titulo}' não encontrada."

        elif action == "show_list":
            titulo = data.get("lista", "")
            lista = get_lista(user_id, titulo)
            if lista:
                itens = get_itens_lista(lista.id)
                if itens:
                    linhas = []
                    for item in itens:
                        status = "✅" if item.status == "feito" else "⬜"
                        linhas.append(f"{status} {item.id}. {item.conteudo}")
                    message = f"📋 {lista.titulo}:\n" + "\n".join(linhas)
                else:
                    message = f"Lista '{lista.titulo}' está vazia."
            else:
                listas = list_listas(user_id)
                if listas:
                    message = "Listas disponíveis:\n" + "\n".join([f"• {l.titulo}" for l in listas])
                else:
                    message = "Nenhuma lista encontrada."

        elif action == "check_list_item":
            item_id = data.get("item_id")
            if item_id:
                marcar_item(int(item_id))
                message = f"✅ Item {item_id} marcado como feito!"
            else:
                message = "Qual o número do item?"

        elif action == "delete_list":
            titulo = data.get("lista", "")
            lista = get_lista(user_id, titulo)
            if lista:
                pending_confirmations[user_id] = {"action": "delete_list", "data": {"lista_id": lista.id, "titulo": lista.titulo}}
                message = f"⚠️ Tem certeza que deseja apagar a lista '{lista.titulo}'?\nResponda sim ou não."
            else:
                message = f"Lista '{titulo}' não encontrada."

        elif action == "ajuda":
            message = gerar_ajuda()

        elif action == "create_habit":
            nome = data.get("nome", user_message)
            criar_habito(user_id, nome)
            message = f"✅ Hábito '{nome}' criado!"

        elif action == "list_habits":
            habitos = list_habitos(user_id)
            if habitos:
                linhas = []
                for h in habitos:
                    streak = get_streak(user_id, h.id)
                    semana = get_registros_semana(user_id, h.id)
                    linhas.append(f"{h.id}. {h.nome} — 🔥 {streak} dias | {semana}x semana")
                message = "💪 Seus hábitos:\n" + "\n".join(linhas)
            else:
                message = "Nenhum hábito cadastrado."

        elif action == "log_habit":
            nome = data.get("nome", "")
            habitos = list_habitos(user_id)
            encontrado = next((h for h in habitos if nome.lower() in h.nome.lower()), None)
            if encontrado:
                registrar_habito(user_id, encontrado.id)
                streak = get_streak(user_id, encontrado.id)
                message = f"✅ '{encontrado.nome}' registrado! 🔥 Streak: {streak} dias"
            else:
                if habitos:
                    message = "Qual hábito?\n" + "\n".join([f"{h.id}. {h.nome}" for h in habitos])
                else:
                    message = "Nenhum hábito cadastrado."

        elif action == "habit_status":
            nome = data.get("nome")
            habitos = list_habitos(user_id)
            if nome:
                encontrado = next((h for h in habitos if nome.lower() in h.nome.lower()), None)
                if encontrado:
                    streak = get_streak(user_id, encontrado.id)
                    semana = get_registros_semana(user_id, encontrado.id)
                    message = f"💪 {encontrado.nome}\n🔥 Streak: {streak} dias\n📅 Semana: {semana}x"
                else:
                    message = "Hábito não encontrado."
            else:
                if habitos:
                    linhas = [f"• {h.nome}: 🔥 {get_streak(user_id, h.id)} dias | {get_registros_semana(user_id, h.id)}x semana" for h in habitos]
                    message = "💪 Hábitos:\n" + "\n".join(linhas)
                else:
                    message = "Nenhum hábito cadastrado."

        elif action == "delete_habit":
            nome = data.get("nome", "")
            habitos = list_habitos(user_id)
            encontrado = next((h for h in habitos if nome.lower() in h.nome.lower()), None)
            if encontrado:
                pending_confirmations[user_id] = {"action": "delete_habit", "data": {"id": encontrado.id, "nome": encontrado.nome}}
                message = f"⚠️ Tem certeza que deseja apagar o hábito '{encontrado.nome}'?\nResponda sim ou não."
            else:
                message = "Hábito não encontrado."

        elif action == "web_search":
            query = data.get("query", user_message)
            await update.message.reply_text("🔍 Buscando...")
            resultado = pesquisar_web(query)
            message = f"🔍 {query}:\n\n{resultado}"

        elif action == "resumo_matinal":
            from app.scheduler import enviar_resumo_matinal
            await enviar_resumo_matinal()
            return

        elif action == "relatorio_semanal":
            from app.scheduler import enviar_relatorio_semanal
            await enviar_relatorio_semanal()
            return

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
    print(f">>> EXECUTAR_DELETE: action={action} data={data}", flush=True)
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

        elif action == "delete_note":
            nota_id = data.get("id")
            if not nota_id:
                notas = list_notas(user_id)
                if notas:
                    nota_id = notas[0].id
            if nota_id:
                apagar_nota(int(nota_id), user_id)
                await update.message.reply_text(f"Nota {nota_id} apagada. ✅")
            else:
                await update.message.reply_text("Nenhuma nota encontrada.")

        elif action == "delete_all_notes":
            apagar_todas_notas(user_id)
            await update.message.reply_text("Todas as notas foram apagadas. ✅")

        elif action == "delete_habit":
            habito_id = data.get("id")
            nome = data.get("nome", "")
            if habito_id:
                apagar_habito(user_id, habito_id)
                await update.message.reply_text(f"Hábito '{nome}' apagado. ✅")
            else:
                await update.message.reply_text("Hábito não encontrado.")

        elif action == "delete_list":
            lista_id = data.get("lista_id")
            titulo = data.get("titulo", "")
            if lista_id:
                apagar_lista(user_id, lista_id)
                await update.message.reply_text(f"Lista '{titulo}' apagada. ✅")
            else:
                await update.message.reply_text("Lista não encontrada.")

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