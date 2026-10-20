from app.models import SessionLocal, Tarefa, Gasto, Lembrete, Nota, Usuario, Habito, RegistroHabito, Lista, ItemLista, init_db
from datetime import datetime, timedelta

init_db()

def add_tarefa(user_id, descricao, categoria, prazo=None):
    db = SessionLocal()
    tarefa = Tarefa(user_id=user_id, descricao=descricao, categoria=categoria, prazo=prazo)
    db.add(tarefa)
    db.commit()
    tarefa_id = tarefa.id
    db.close()
    return tarefa_id

def list_tarefas(user_id, categoria=None):
    db = SessionLocal()
    query = db.query(Tarefa).filter(Tarefa.user_id == user_id, Tarefa.status == "aberta")
    if categoria:
        query = query.filter(Tarefa.categoria == categoria)
    tarefas = query.all()
    db.close()
    return tarefas

def complete_tarefa(user_id, tarefa_id):
    db = SessionLocal()
    tarefa = db.query(Tarefa).filter(Tarefa.id == tarefa_id, Tarefa.user_id == user_id).first()
    if tarefa:
        tarefa.status = "concluida"
        db.commit()
    db.close()

def delete_tarefa(user_id, tarefa_id):
    db = SessionLocal()
    tarefa = db.query(Tarefa).filter(Tarefa.id == tarefa_id, Tarefa.user_id == user_id).first()
    deleted = tarefa is not None
    if tarefa:
        db.delete(tarefa)
        db.commit()
    db.close()
    return deleted

def add_gasto(user_id, descricao, valor, categoria, data_gasto=None):
    db = SessionLocal()
    gasto = Gasto(user_id=user_id, descricao=descricao, valor=valor, categoria=categoria)
    if data_gasto:
        gasto.criado_em = data_gasto
    db.add(gasto)
    db.commit()
    db.close()

def list_gastos(user_id, data_inicio=None, data_fim=None):
    db = SessionLocal()
    query = db.query(Gasto).filter(Gasto.user_id == user_id)
    if data_inicio:
        query = query.filter(Gasto.criado_em >= data_inicio)
    if data_fim:
        query = query.filter(Gasto.criado_em <= data_fim)
    gastos = query.order_by(Gasto.criado_em.desc()).all()
    db.close()
    total = sum(g.valor for g in gastos)
    return total, gastos

def apagar_todos_gastos(user_id):
    db = SessionLocal()
    db.query(Gasto).filter(Gasto.user_id == user_id).delete(synchronize_session=False)
    db.commit()
    db.close()

def apagar_gastos_filtrado(user_id, data_inicio=None, data_fim=None, categoria=None, descricao=None):
    db = SessionLocal()
    query = db.query(Gasto).filter(Gasto.user_id == user_id)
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

def add_nota(user_id, conteudo, tags=None):
    db = SessionLocal()
    nota = Nota(user_id=user_id, conteudo=conteudo, tags=tags)
    db.add(nota)
    db.commit()
    nota_id = nota.id
    db.close()
    return nota_id

def list_notas(user_id, tag=None):
    db = SessionLocal()
    query = db.query(Nota).filter(Nota.user_id == user_id)
    if tag:
        query = query.filter(Nota.tags.ilike(f"%{tag}%"))
    notas = query.order_by(Nota.criada_em.desc()).all()
    db.expunge_all()
    db.close()
    return notas

def apagar_nota(nota_id, user_id):
    db = SessionLocal()
    nota = db.query(Nota).filter(Nota.id == nota_id, Nota.user_id == user_id).first()
    if nota:
        db.delete(nota)
        db.commit()
    db.close()

def apagar_todas_notas(user_id):
    db = SessionLocal()
    db.query(Nota).filter(Nota.user_id == user_id).delete(synchronize_session=False)
    db.commit()
    db.close()

def registrar_usuario(user_id, nome=None):
    db = SessionLocal()
    usuario = db.query(Usuario).filter(Usuario.user_id == user_id).first()
    if not usuario:
        usuario = Usuario(user_id=user_id, nome=nome)
        db.add(usuario)
        db.commit()
    db.close()

def get_todos_usuarios():
    db = SessionLocal()
    usuarios = db.query(Usuario).all()
    db.expunge_all()
    db.close()
    return usuarios

def criar_habito(user_id, nome):
    db = SessionLocal()
    habito = Habito(user_id=user_id, nome=nome)
    db.add(habito)
    db.commit()
    habito_id = habito.id
    db.close()
    return habito_id

def list_habitos(user_id):
    db = SessionLocal()
    habitos = db.query(Habito).filter(Habito.user_id == user_id, Habito.ativo == True).all()
    db.expunge_all()
    db.close()
    return habitos

def registrar_habito(user_id, habito_id):
    db = SessionLocal()
    registro = RegistroHabito(user_id=user_id, habito_id=habito_id, data=datetime.now())
    db.add(registro)
    db.commit()
    db.close()

def get_streak(user_id, habito_id):
    db = SessionLocal()
    registros = db.query(RegistroHabito).filter(
        RegistroHabito.user_id == user_id,
        RegistroHabito.habito_id == habito_id
    ).order_by(RegistroHabito.data.desc()).all()
    db.close()

    if not registros:
        return 0

    streak = 0
    hoje = datetime.now().date()
    data_check = hoje

    datas = list(set([r.data.date() for r in registros]))
    datas.sort(reverse=True)

    for data in datas:
        if data == data_check or data == data_check - timedelta(days=1):
            streak += 1
            data_check = data
        else:
            break

    return streak

def get_registros_semana(user_id, habito_id):
    db = SessionLocal()
    inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=7)
    registros = db.query(RegistroHabito).filter(
        RegistroHabito.user_id == user_id,
        RegistroHabito.habito_id == habito_id,
        RegistroHabito.data >= inicio
    ).all()
    db.close()
    return len(registros)

def apagar_habito(user_id, habito_id):
    db = SessionLocal()
    habito = db.query(Habito).filter(Habito.id == habito_id, Habito.user_id == user_id).first()
    if habito:
        habito.ativo = False
        db.commit()
    db.close()

def criar_lista(user_id, titulo):
    db = SessionLocal()
    lista = Lista(user_id=user_id, titulo=titulo)
    db.add(lista)
    db.commit()
    lista_id = lista.id
    db.close()
    return lista_id

def get_lista(user_id, titulo):
    db = SessionLocal()
    lista = db.query(Lista).filter(
        Lista.user_id == user_id,
        Lista.titulo.ilike(f"%{titulo}%")
    ).first()
    db.expunge_all() if lista else None
    db.close()
    return lista

def list_listas(user_id):
    db = SessionLocal()
    listas = db.query(Lista).filter(Lista.user_id == user_id).all()
    db.expunge_all()
    db.close()
    return listas

def add_item_lista(user_id, lista_id, conteudo):
    db = SessionLocal()
    lista = db.query(Lista).filter(Lista.id == lista_id, Lista.user_id == user_id).first()
    if not lista:
        db.close()
        return None
    item = ItemLista(user_id=user_id, lista_id=lista_id, conteudo=conteudo)
    db.add(item)
    db.commit()
    item_id = item.id
    db.close()
    return item_id

def get_itens_lista(user_id, lista_id):
    db = SessionLocal()
    itens = db.query(ItemLista).filter(ItemLista.lista_id == lista_id, ItemLista.user_id == user_id).order_by(ItemLista.id).all()
    db.expunge_all()
    db.close()
    return itens

def marcar_item(user_id, item_id, status="feito"):
    db = SessionLocal()
    item = db.query(ItemLista).filter(ItemLista.id == item_id, ItemLista.user_id == user_id).first()
    if item:
        item.status = status
        db.commit()
    db.close()

def apagar_lista(user_id, lista_id):
    db = SessionLocal()
    lista = db.query(Lista).filter(Lista.id == lista_id, Lista.user_id == user_id).first()
    if not lista:
        db.close()
        return False
    db.query(ItemLista).filter(ItemLista.lista_id == lista_id).delete(synchronize_session=False)
    db.delete(lista)
    db.commit()
    db.close()
    return True
