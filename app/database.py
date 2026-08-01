from app.models import SessionLocal, Tarefa, Gasto, Lembrete, init_db
from datetime import datetime, timedelta

init_db()

def add_tarefa(descricao, categoria, prazo=None):
    db = SessionLocal()
    tarefa = Tarefa(descricao=descricao, categoria=categoria, prazo=prazo)
    db.add(tarefa)
    db.commit()
    tarefa_id = tarefa.id
    db.close()
    return tarefa_id

def list_tarefas(categoria=None):
    db = SessionLocal()
    query = db.query(Tarefa).filter(Tarefa.status == "aberta")
    if categoria:
        query = query.filter(Tarefa.categoria == categoria)
    tarefas = query.all()
    db.close()
    return tarefas

def complete_tarefa(tarefa_id):
    db = SessionLocal()
    tarefa = db.query(Tarefa).filter(Tarefa.id == tarefa_id).first()
    if tarefa:
        tarefa.status = "concluida"
        db.commit()
    db.close()

def add_gasto(descricao, valor, categoria, data_gasto=None):
    db = SessionLocal()
    gasto = Gasto(descricao=descricao, valor=valor, categoria=categoria)
    if data_gasto:
        gasto.criado_em = data_gasto
    db.add(gasto)
    db.commit()
    db.close()

def list_gastos(data_inicio=None, data_fim=None):
    db = SessionLocal()
    query = db.query(Gasto)
    if data_inicio:
        query = query.filter(Gasto.criado_em >= data_inicio)
    if data_fim:
        query = query.filter(Gasto.criado_em <= data_fim)
    gastos = query.order_by(Gasto.criado_em.desc()).all()
    db.close()
    total = sum(g.valor for g in gastos)
    return total, gastos

def apagar_todos_gastos():
    db = SessionLocal()
    db.query(Gasto).delete(synchronize_session=False)
    db.commit()
    db.close()

def apagar_gastos_filtrado(data_inicio=None, data_fim=None, categoria=None, descricao=None):
    db = SessionLocal()
    query = db.query(Gasto)
    if data_inicio:
        query = query.filter(Gasto.criado_em >= data_inicio)
    if data_fim:
        query = query.filter(Gasto.criado_em <= data_fim)
    if categoria:
        query = query.filter(Gasto.categoria == categoria)
    if descricao:
        query = query.filter(Gasto.descricao.ilike(f"%{descricao}%"))
    total = query.count()
    query.delete(synchronize_session=False)
    db.commit()
    db.close()
    return total

def add_lembrete(user_id, descricao, data_hora, recorrente=False, frequencia=None):
    db = SessionLocal()
    lembrete = Lembrete(
        user_id=user_id,
        descricao=descricao,
        data_hora=data_hora,
        recorrente=recorrente,
        frequencia=frequencia
    )
    db.add(lembrete)
    db.commit()
    lembrete_id = lembrete.id
    db.close()
    return lembrete_id

def list_lembretes(user_id):
    db = SessionLocal()
    lembretes = db.query(Lembrete).filter(
        Lembrete.user_id == user_id,
        Lembrete.ativo == True
    ).order_by(Lembrete.data_hora).all()
    db.close()
    return lembretes

def desativar_lembrete(lembrete_id):
    db = SessionLocal()
    lembrete = db.query(Lembrete).filter(Lembrete.id == lembrete_id).first()
    if lembrete:
        lembrete.ativo = False
        db.commit()
    db.close()

def get_lembretes_ativos():
    db = SessionLocal()
    lembretes = db.query(Lembrete).filter(Lembrete.ativo == True).all()
    db.close()
    return lembretes

def apagar_todos_lembretes(user_id):
    db = SessionLocal()
    db.query(Lembrete).filter(Lembrete.user_id == user_id).delete(synchronize_session=False)
    db.commit()
    db.close()

def apagar_lembretes_filtrado(user_id, data_inicio=None, data_fim=None, descricao=None):
    db = SessionLocal()
    query = db.query(Lembrete).filter(Lembrete.user_id == user_id)
    if data_inicio:
        query = query.filter(Lembrete.data_hora >= data_inicio)
    if data_fim:
        query = query.filter(Lembrete.data_hora <= data_fim)
    if descricao:
        query = query.filter(Lembrete.descricao.ilike(f"%{descricao}%"))
    total = query.count()
    query.delete(synchronize_session=False)
    db.commit()
    db.close()
    return total