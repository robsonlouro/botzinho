from app.models import engine
from sqlalchemy import text

print("Migrando colunas para BIGINT...")
with engine.connect() as conn:
    tabelas = [
        "lembretes", "notas", "usuarios",
        "habitos", "registros_habitos", "listas", "itens_lista"
    ]
    for tabela in tabelas:
        try:
            conn.execute(text(f"ALTER TABLE {tabela} ALTER COLUMN user_id TYPE BIGINT"))
            print(f"OK: {tabela}")
        except Exception as e:
            print(f"ERRO {tabela}: {e}")
    conn.commit()
print("Migracao concluida!")