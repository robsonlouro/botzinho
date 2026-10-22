from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
from app.database import get_lembretes_ativos, desativar_lembrete, add_lembrete, get_todos_usuarios

scheduler = AsyncIOScheduler()
bot_app = None

async def init_scheduler(app):
    global bot_app
    bot_app = app
    scheduler.start()
    recarregar_lembretes()
    agendar_resumo_matinal()
    agendar_relatorio_semanal()

async def disparar_lembrete(user_id, descricao, lembrete_id, recorrente, frequencia, data_hora):
    global bot_app
    if bot_app:
        await bot_app.bot.send_message(chat_id=user_id, text=f"🔔 Lembrete: {descricao}")

    if recorrente and frequencia:
        if frequencia == "diario":
            nova_data = data_hora + timedelta(days=1)
        elif frequencia == "semanal":
            nova_data = data_hora + timedelta(weeks=1)
        else:
            nova_data = None

        if nova_data:
            novo_id = add_lembrete(user_id, descricao, nova_data, recorrente=True, frequencia=frequencia)
            agendar_lembrete(user_id, descricao, nova_data, novo_id, recorrente=True, frequencia=frequencia)

    desativar_lembrete(lembrete_id)

def agendar_lembrete(user_id, descricao, data_hora, lembrete_id, recorrente=False, frequencia=None):
    # O mobile envia ISO-8601 com timezone (normalmente UTC), enquanto os
    # lembretes antigos do banco podem ser datetime ingênuos. Compare usando
    # o mesmo tipo de datetime para não rejeitar o lembrete após persistir.
    agora = datetime.now(data_hora.tzinfo) if data_hora.tzinfo else datetime.now()
    if data_hora <= agora:
        if recorrente and frequencia == "diario":
            data_hora = data_hora + timedelta(days=1)
        elif recorrente and frequencia == "semanal":
            data_hora = data_hora + timedelta(weeks=1)
        else:
            print(f">>> Lembrete {lembrete_id} ignorado - data no passado", flush=True)
            return

    scheduler.add_job(
        disparar_lembrete,
        trigger="date",
        run_date=data_hora,
        args=[user_id, descricao, lembrete_id, recorrente, frequencia, data_hora],
        id=f"lembrete_{lembrete_id}"
    )
    print(f">>> Lembrete agendado para {data_hora}", flush=True)

def recarregar_lembretes():
    lembretes = get_lembretes_ativos()
    for l in lembretes:
        agendar_lembrete(l.user_id, l.descricao, l.data_hora, l.id, l.recorrente, l.frequencia)

async def enviar_resumo_matinal():
    global bot_app
    if not bot_app:
        return

    from app.database import list_tarefas, list_lembretes, list_gastos
    usuarios = get_todos_usuarios()

    for usuario in usuarios:
        user_id = usuario.user_id
        try:
            partes = ["🌅 Bom dia! Aqui está seu resumo:\n"]

            tarefas = list_tarefas(user_id)
            if tarefas:
                partes.append("📋 Tarefas abertas:")
                for t in tarefas:
                    linha = f"• {t.descricao} [{t.categoria}]"
                    if t.prazo:
                        linha += f" — prazo: {t.prazo.strftime('%d/%m às %H:%M')}"
                    partes.append(linha)
            else:
                partes.append("📋 Nenhuma tarefa aberta.")

            lembretes_hoje = list_lembretes(user_id)
            hoje = datetime.now().date()
            lembretes_do_dia = [l for l in lembretes_hoje if l.data_hora.date() == hoje]
            if lembretes_do_dia:
                partes.append("\n🔔 Lembretes de hoje:")
                for l in lembretes_do_dia:
                    partes.append(f"• {l.descricao} às {l.data_hora.strftime('%H:%M')}")
            else:
                partes.append("\n🔔 Nenhum lembrete para hoje.")

            ontem = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
            hoje_inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            total, gastos = list_gastos(user_id, ontem, hoje_inicio)
            if gastos:
                partes.append(f"\n💸 Gastos de ontem: R${total:.2f}")
                for g in gastos:
                    partes.append(f"• {g.descricao}: R${g.valor:.2f} ({g.categoria})")
            else:
                partes.append("\n💸 Nenhum gasto registrado ontem.")

            mensagem = "\n".join(partes)
            await bot_app.bot.send_message(chat_id=user_id, text=mensagem)

        except Exception as e:
            print(f">>> ERRO resumo matinal user {user_id}: {e}", flush=True)

async def enviar_relatorio_semanal():
    global bot_app
    if not bot_app:
        return

    from app.database import list_tarefas, list_gastos
    usuarios = get_todos_usuarios()

    for usuario in usuarios:
        user_id = usuario.user_id
        try:
            hoje = datetime.now()
            inicio_semana = (hoje - timedelta(days=hoje.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
            fim_semana = hoje.replace(hour=23, minute=59, second=59)

            partes = ["📊 Relatório semanal:\n"]

            total, gastos = list_gastos(user_id, inicio_semana, fim_semana)
            if gastos:
                por_categoria = {}
                for g in gastos:
                    por_categoria[g.categoria] = por_categoria.get(g.categoria, 0) + g.valor
                partes.append("💸 Gastos da semana por categoria:")
                for cat, val in sorted(por_categoria.items(), key=lambda x: x[1], reverse=True):
                    partes.append(f"• {cat}: R${val:.2f}")
                partes.append(f"\nTotal: R${total:.2f}")
            else:
                partes.append("💸 Nenhum gasto registrado essa semana.")

            tarefas_abertas = list_tarefas(user_id)
            partes.append(f"\n📋 Tarefas abertas: {len(tarefas_abertas)}")
            if tarefas_abertas:
                for t in tarefas_abertas:
                    partes.append(f"• {t.descricao} [{t.categoria}]")

            mensagem = "\n".join(partes)
            await bot_app.bot.send_message(chat_id=user_id, text=mensagem)

        except Exception as e:
            print(f">>> ERRO relatorio semanal user {user_id}: {e}", flush=True)

def agendar_resumo_matinal():
    scheduler.add_job(
        enviar_resumo_matinal,
        trigger="cron",
        hour=8,
        minute=0,
        id="resumo_matinal"
    )
    print(">>> Resumo matinal agendado para 08:00", flush=True)

def agendar_relatorio_semanal():
    scheduler.add_job(
        enviar_relatorio_semanal,
        trigger="cron",
        day_of_week="sun",
        hour=11,
        minute=0,
        id="relatorio_semanal"
    )
    print(">>> Relatório semanal agendado para domingo 11:00", flush=True)
