from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta
from app.database import get_lembretes_ativos, desativar_lembrete, add_lembrete

scheduler = AsyncIOScheduler()
bot_app = None

async def init_scheduler(app):
    global bot_app
    bot_app = app
    scheduler.start()
    recarregar_lembretes()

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
    # Se horario ja passou, agenda pro proximo ciclo
    if data_hora <= datetime.now():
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