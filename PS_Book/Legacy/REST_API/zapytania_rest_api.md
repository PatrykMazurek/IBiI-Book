# Zapytania REST API

W języku Python możemy zastosować biblioteki, które pozwalają na wykonywanie zapytań REST API do serwera. Najpopularniejsze z nich to `requests`, `httpx` oraz wbudowana w bibliotekę standardową `urllib` (nie wymaga dodatkowej instalacji).

Aby zainstalować zewnętrzne biblioteki, użyj menedżera `pip`:

```bash
pip install requests httpx
```

## Pobieranie danych (GET)

Poniższy przykład przedstawia, jak pobierać dane za pomocą metody `GET`:

```python
import requests

url = "https://jsonplaceholder.typicode.com/posts/1"

# Wysłanie zapytania GET do API
response = requests.get(url)

# Sprawdzenie, czy zapytanie zakończyło się sukcesem (kod 200 OK)
if response.status_code == 200:
    # Automatyczne parsowanie odpowiedzi z formatu JSON do słownika Pythona
    data = response.json()
    print("Tytuł posta:", data["title"])
else:
    print(f"Błąd pobierania danych. Kod statusu: {response.status_code}")
```

Czasami API wymaga przekazania dodatkowych parametrów wyszukiwania lub filtrowania w adresie URL (np. `?limit=10`). Z kolei dane wrażliwe, takie jak klucze autoryzacyjne czy tokeny, należy przesyłać w nagłówkach HTTP (np. `Authorization`), a nie w adresie URL, ponieważ adresy często trafiają do logów serwera oraz historii przeglądarki.

```python
import requests

url = "https://api.example.com/data"

# Parametry doklejane do adresu URL (Query Parameters)
query_params = {
    "limit": 10,
    "category": "tech"
}

# Nagłówki zawierające m.in. token autoryzacyjny i oczekiwany format odpowiedzi
headers = {
    "Authorization": "Bearer TWOJ_KLUCZ_API",
    "Accept": "application/json"
}

response = requests.get(url, params=query_params, headers=headers)
```

## Tworzenie zasobów (POST)

Metoda `POST` służy do wysyłania nowych danych na serwer w celu utworzenia nowego zasobu. Dane przekazywane są w ciele żądania (ang. *request body*), najczęściej w formacie JSON. Poprawne utworzenie zasobu zazwyczaj zwraca kod statusu `201 Created`.

```python
import requests

url = "https://jsonplaceholder.typicode.com/posts"
payload_post = {
    "title": "Nowy wpis",
    "body": "Treść nowego posta wysłana przez API",
    "userId": 1
}

# Argument json= automatycznie serializuje słownik do JSON i ustawia nagłówek Content-Type
response = requests.post(url, json=payload_post)

print(f"Status: {response.status_code}")  # Zazwyczaj 201 Created
print("Utworzony zasób:", response.json())
```

## Aktualizacja i podmiana danych (PUT i PATCH)

Pełną aktualizację wybranego zasobu możemy wykonać za pomocą metody `PUT`. Podmienia ona cały rekord, dlatego w przypadku pominięcia jakiegoś pola w wysyłanym obiekcie, może ono zostać usunięte lub nadpisane wartością domyślną (np. `null`).

```python
import requests

# Odwołujemy się do konkretnego zasobu (w URL znajduje się ID posta: 1)
url = "https://jsonplaceholder.typicode.com/posts/1"
payload_put = {
    "id": 1,
    "title": "Zaktualizowany tytuł",
    "body": "Całkowicie nowa treść posta",
    "userId": 1
}

response = requests.put(url, json=payload_put)
print(f"Status: {response.status_code}")  # Zazwyczaj 200 OK
```

Jeżeli chcemy zaktualizować tylko fragment danych, należy zastosować metodę `PATCH`. Działa ona podobnie do `PUT`, ale modyfikuje wyłącznie wskazane pola, pozostawiając resztę zasobu bez zmian.

```python
import requests

url = "https://jsonplaceholder.typicode.com/posts/1"

# Wysyłamy tylko to pole, które uległo zmianie. Reszta zostaje nienaruszona.
payload_patch = {"title": "Poprawiona literówka w tytule"}

response = requests.patch(url, json=payload_patch)
print(f"Status: {response.status_code}")  # Zazwyczaj 200 OK
print("Zaktualizowany zasób:", response.json())
```

## Usuwanie zasobów (DELETE)

Usuwanie zasobów przez REST API można wykonać w poniższy sposób:

```python
import requests

# Wskazujemy post o ID 1 do usunięcia
url = "https://jsonplaceholder.typicode.com/posts/1"

response = requests.delete(url)
print(f"Status: {response.status_code}")  # Zazwyczaj 200 OK lub 204 No Content
```

## Pomocnicze informacje: Timeout

Aby uniknąć zawieszenia aplikacji w sytuacji, gdy serwer nie odpowiada, należy zawsze przekazywać parametr `timeout` do wywołania zapytania.

```python
import requests

url = "https://jsonplaceholder.typicode.com/posts/1"

try:
    # Czekaj maksymalnie 5 sekund. Możesz też podać krotkę (czas_łączenia, czas_odczytu), np. timeout=(3.05, 10)
    response = requests.get(url, timeout=5)
    response.raise_for_status()  # Wyrzuca wyjątek dla kodów HTTP 4xx i 5xx
except requests.exceptions.Timeout:
    print("Serwer nie odpowiedział w wyznaczonym czasie.")
```

## Przechwytywanie wyjątków i limity zapytań

Standardowe sprawdzanie kodu odpowiedzi (`if response.status_code == 200`) można zastąpić metodą `response.raise_for_status()`, która automatycznie zgłosi wyjątek w przypadku błędów klienta (`4xx`) lub serwera (`5xx`). Pozwala to na przejrzystą obsługę różnych kategorii błędów w blokach `try...except`:

```python
import requests

try:
    response = requests.get("https://api.example.com/data", timeout=5)
    response.raise_for_status()
    data = response.json()

except requests.exceptions.HTTPError as err_http:
    print(f"Błąd HTTP: {err_http}")  # Np. 404 Not Found, 401 Unauthorized
except requests.exceptions.ConnectionError as err_conn:
    print(f"Błąd połączenia (np. brak internetu, błąd DNS): {err_conn}")
except requests.exceptions.Timeout as err_timeout:
    print(f"Timeout: {err_timeout}")
except requests.exceptions.RequestException as err:
    print(f"Inny krytyczny błąd: {err}")
```

Większość komercyjnych API nakłada limit możliwych zapytań wykonywanych w jednostce czasu (tzw. *Rate Limiting*). Przekroczenie limitu skutkuje zwróceniem błędu HTTP `429 Too Many Requests` oraz często nagłówka `Retry-After` z informacją, ile sekund trzeba odczekać przed kolejną próbą.

```python
import time
import requests

def fetch_data(url, max_retries=3):
    for attempt in range(max_retries):
        response = requests.get(url, timeout=5)

        if response.status_code == 429:
            # Pobieramy czas oczekiwania z nagłówka (domyślnie 10 sekund).
            # W systemach produkcyjnych często stosuje się tu także strategię exponential backoff.
            retry_after = int(response.headers.get("Retry-After", 10))
            print(f"Przekroczono limit (próba {attempt + 1}/{max_retries}). Czekam {retry_after} sekund...")
            time.sleep(retry_after)
            continue

        response.raise_for_status()
        return response.json()

    raise RuntimeError("Przekroczono maksymalną liczbę prób pobrania danych.")
```

## Zadania

1. Korzystając z adresu `https://open-meteo.com/`, stwórz aplikację, która odczyta prognozę pogody na 3 dni. W informacji zwróć temperaturę i prędkość wiatru. Przygotuj 5 dowolnych lokalizacji i pozwól użytkownikowi wybrać, dla której lokalizacji ma pobrać pogodę. Nie kopiuj całych linków, tylko stwórz parametry i dodaj je w metodzie `request.GET()`. Wyniki przedstaw w czytelny sposób.
2. Korzystając z adresu `https://www.omdbapi.com/`, stwórz aplikację, która zwróci informacje w czytelny sposób informacje o filmach lub serialach. Stwórz odpowiednie zapytania, aby wyszukiwać filmy po tytule, typie lub roku wydania filmu. W celu wykonania zadania można skorzystać z udostępnionego klucza api d8ad4e9f.