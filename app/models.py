from sqlalchemy import create_engine, Column, Integer, BigInteger, String, Float, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///botzinho.db")

if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
else:
    engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

class Tarefa(Base):
    __tablename__ = "tarefas"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=True)
    descricao = Column(String)
    categoria = Column(String)
    status = Column(String, default="aberta")
    prazo = Column(DateTime, nullable=True)
    criada_em = Column(DateTime, default=datetime.now)

class Gasto(Base):
    __tablename__ = "gastos"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=True)
    descricao = Column(String)
    valor = Column(Float)
    categoria = Column(String)
    criado_em = Column(DateTime, default=datetime.now)

class Lembrete(Base):
    __tablename__ = "lembretes"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger)
    descricao = Column(String)
    data_hora = Column(DateTime)
    recorrente = Column(Boolean, default=False)
    frequencia = Column(String, nullable=True)
    ativo = Column(Boolean, default=True)
    criada_em = Column(DateTime, default=datetime.now)

class Nota(Base):
    __tablename__ = "notas"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger)
    conteudo = Column(String)
    tags = Column(String, nullable=True)
    criada_em = Column(DateTime, default=datetime.now)

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, unique=True)
    nome = Column(String, nullable=True)
    criado_em = Column(DateTime, default=datetime.now)

class Habito(Base):
    __tablename__ = "habitos"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger)
    nome = Column(String)
    ativo = Column(Boolean, default=True)
    criado_em = Column(DateTime, default=datetime.now)

class RegistroHabito(Base):
    __tablename__ = "registros_habitos"
    id = Column(Integer, primary_key=True)
    habito_id = Column(Integer)
    user_id = Column(BigInteger)
    data = Column(DateTime, default=datetime.now)

class Lista(Base):
    __tablename__ = "listas"
    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger)
    titulo = Column(String)
    criada_em = Column(DateTime, default=datetime.now)

class ItemLista(Base):
    __tablename__ = "itens_lista"
    id = Column(Integer, primary_key=True)
    lista_id = Column(Integer)
    user_id = Column(BigInteger)
    conteudo = Column(String)
    status = Column(String, default="pendente")
    criado_em = Column(DateTime, default=datetime.now)

def init_db():
    Base.metadata.create_all(engine)