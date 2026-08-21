from app.models import Base, engine

print("Criando tabelas...")
Base.metadata.create_all(engine)
print("Tabelas criadas!")

from sqlalchemy import inspect
inspector = inspect(engine)
tabelas = inspector.get_table_names()
print(f"Tabelas existentes: {tabelas}")