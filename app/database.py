from app.models import SessionLocal, Tarefa, Gasto, init_db
from datetime import datetime, timedelta

init_db()

def add_tarefa(descricao, categoria):
    db = SessionLocal()
    tarefa = Tarefa(descricao=descricao, categoria=categoria)
    db.add(tarefa)
    db.commit()
    db.close()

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
