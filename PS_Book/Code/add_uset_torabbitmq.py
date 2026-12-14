import requests
from urllib.parse import quote

# Konfiguracja połączenia z RabbitMQ Management API
RABBIT_HOST = "http://pi-server.local:15672"
ADMIN_USER = "kalo"
ADMIN_PASS = "kalo"


def create_rabbitmq_user(username, password, tags="", vhost="/",
                         configure=".*", write=".*", read=".*"):
    """
    Tworzy użytkownika w RabbitMQ i nadaje mu uprawnienia do vhosta.
    Dostępne tagi: 'administrator', 'monitoring', 'policymaker', 'management' lub '' (brak).
    """
    auth = (ADMIN_USER, ADMIN_PASS)
    headers = {"Content-Type": "application/json"}

    # 1. Tworzenie użytkownika
    user_url = f"{RABBIT_HOST}/api/users/{quote(username, safe='')}"
    user_payload = {
        "password": password,
        "tags": tags
    }

    resp = requests.put(user_url, auth=auth, headers=headers, json=user_payload)
    if resp.status_code not in (201, 204):
        print(f"Błąd tworzenia użytkownika '{username}': {resp.status_code} - {resp.text}")
        return False

    print(f"Użytkownik '{username}' został utworzony (lub zaktualizowany).")

    # 2. Nadawanie uprawnień do vhosta (domyślny '/' musi być zakodowany jako '%2F')
    vhost_encoded = quote(vhost, safe="")
    perm_url = f"{RABBIT_HOST}/api/permissions/{vhost_encoded}/{quote(username, safe='')}"
    perm_payload = {
        "configure": configure,
        "write": write,
        "read": read
    }

    perm_resp = requests.put(perm_url, auth=auth, headers=headers, json=perm_payload)
    if perm_resp.status_code not in (201, 204):
        print(f"Błąd nadawania uprawnień dla '{username}': {perm_resp.status_code} - {perm_resp.text}")
        return False

    print(f"Nadano uprawnienia dla '{username}' na vhost '{vhost}'.")
    return True


if __name__ == "__main__":
    # Przykład użycia
    student = [123456] # lista z numerami indeksów

    for s in student:
        create_rabbitmq_user(
        username=f"s{s}",
        password=f"h{s}",
        tags="management",  # np. dostęp do panelu webowego
        vhost="/"
    )