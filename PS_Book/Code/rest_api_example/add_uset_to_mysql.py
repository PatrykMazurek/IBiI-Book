import mysql.connector
from mysql.connector import Error

# Dane dostępowe administratora (root) do bazy w Dockerze
DB_CONFIG = {
    "host": "127.0.0.1",  # localhost (użyj 127.0.0.1, żeby wymusić połączenie po TCP)
    "port": 3306,         # port zmapowany z kontenera Dockera
    "user": "admin",
    "password": "admin_r_ms"
}


def create_mysql_user(username, password, database="moja_baza", host="%"):
    """
    Tworzy użytkownika w MySQL i nadaje mu podstawowe uprawnienia do wskazanej bazy.
    host='%' pozwala użytkownikowi łączyć się z dowolnego IP (kluczowe przy Dockerze).
    """
    conn = None
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        # 1. Tworzenie użytkownika
        cursor.execute(
            "CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s",
            (username, host, password)
        )

        # 2. Nadanie uprawnień (np. CRUD; zmień na ALL PRIVILEGES, jeśli ma mieć pełny dostęp)
        db_target = "*" if database == "*" else f"`{database}`"
        cursor.execute(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON {db_target}.* TO %s@%s",
            (username, host)
        )

        # 3. Zastosowanie zmian
        cursor.execute("FLUSH PRIVILEGES")
        conn.commit()
        print(f"Użytkownik '{username}'@'{host}' utworzony z dostępem do '{database}'.")

    except Error as e:
        print(f"Błąd MySQL: {e}")
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


if __name__ == "__main__":
    student = [123456]

    for s in student:
        create_mysql_user(
            username=f"s{s}",
            password=f"h{s}",
            database="db_1"  # wpisz "*" jeśli ma mieć dostęp do wszystkich baz
        )