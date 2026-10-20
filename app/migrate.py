from sqlalchemy import inspect, text

from app.models import engine


def add_column_if_missing(connection, table, column):
    columns = {c["name"] for c in inspect(connection).get_columns(table)}
    if column not in columns:
        connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} BIGINT"))
        print(f"OK: {table}.{column}")
    else:
        print(f"SKIP: {table}.{column} ja existe")


def migrate():
    print("Migrando isolamento por usuario...")
    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            for tabela in [
                "lembretes", "notas", "usuarios",
                "habitos", "registros_habitos", "listas", "itens_lista"
            ]:
                # Cada alteração tem seu próprio savepoint para que uma coluna
                # já convertida não impeça as próximas operações da migração.
                try:
                    with conn.begin_nested():
                        conn.execute(text(f"ALTER TABLE {tabela} ALTER COLUMN user_id TYPE BIGINT"))
                    print(f"OK: {tabela}.user_id BIGINT")
                except Exception as exc:
                    print(f"SKIP: {tabela}.user_id ({exc})")

        add_column_if_missing(conn, "tarefas", "user_id")
        add_column_if_missing(conn, "gastos", "user_id")

    print("Migracao concluida. Registros legados sem user_id permanecem inacessiveis ate serem associados ou removidos.")


if __name__ == "__main__":
    migrate()
