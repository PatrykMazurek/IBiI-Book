# Budowa REST API w Pythonie (FastAPI)

Do budowy własnego REST API w języku Python można zastosować bibliotekę [`fastapi`](https://fastapi.tiangolo.com/), która udostępnia nowoczesne mechanizmy ułatwiające komunikację HTTP, automatyczną walidację danych oraz generowanie dokumentacji.

## Instalacja i uruchomienie

Przed rozpoczęciem pracy należy zainstalować bibliotekę wraz z serwerem ASGI (np. `uvicorn`), który uruchomi aplikację. Najwygodniej skorzystać ze standardowego pakietu FastAPI:

```bash
pip install "fastapi[standard]"
```

Aby uruchomić serwer deweloperski (zakładając, że kod znajduje się w pliku `main.py`), należy użyć polecenia:

```bash
fastapi dev main.py
```

Po uruchomieniu aplikacji pod adresem `http://127.0.0.1:8000/docs` dostępna jest automatyczna, interaktywna dokumentacja (Swagger UI), która pozwala wygodnie testować wszystkie utworzone endpointy bezpośrednio z przeglądarki.

---

## Modele danych i inicjalizacja aplikacji

Podstawą pracy z aplikacją REST API w FastAPI są **modele danych (schematy)** oparte na bibliotece **Pydantic**. Odpowiadają one za automatyczną walidację typów oraz serializację danych przesyłanych w formacie JSON.

```python
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel

# Tworzenie głównego obiektu aplikacji FastAPI
app = FastAPI()


# Model pełnego zasobu (wymagany przy tworzeniu i pełnej aktualizacji)
class Book(BaseModel):
    title: str
    author: str
    year: int


# Model do częściowej aktualizacji (wszystkie pola są opcjonalne)
class BookUpdate(BaseModel):
    title: str | None = None
    author: str | None = None
    year: int | None = None


# Tymczasowy magazyn danych w pamięci (in-memory) symulujący bazę danych
books = {
    1: {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "year": 2008
    },
    2: {
        "title": "Fluent Python",
        "author": "Luciano Ramalho",
        "year": 2015
    }
}
```

Powyższy kod definiuje klasy `Book` oraz `BookUpdate`, które w dalszym etapie będą wykorzystywane do walidacji danych przychodzących w żądaniach HTTP.

---

## Operacje CRUD

Poniższe endpointy odwołują się do zdefiniowanych modeli i wykonują podstawowe operacje (Create, Read, Update, Delete) na słowniku `books`.

### Endpoint `GET`

Punkt pozwalający na pobieranie danych z serwera.

```python
# Pobieranie głównego komunikatu powitalnego
@app.get("/")
def home():
    return {"message": "API do zarządzania książkami"}


# Pobieranie wszystkich książek
@app.get("/books")
def get_books():
    return books


# Pobieranie wybranej książki po ID
@app.get("/books/{book_id}")
def get_book(book_id: int):
    if book_id not in books:
        raise HTTPException(status_code=404, detail="Książka nie została znaleziona")
    return books[book_id]
```

### Endpoint `POST`

Punkt wykonujący żądanie dodania nowego rekordu do zbioru danych. Metoda `model_dump()` (Pydantic v2) automatycznie konwertuje obiekt modelu na słownik Pythona.

```python
@app.post("/books", status_code=201)
def create_book(book: Book):
    new_id = max(books.keys()) + 1 if books else 1
    books[new_id] = book.model_dump()

    return {
        "id": new_id,
        "book": books[new_id]
    }
```

### Endpointy `PUT` i `PATCH`

Punkty, za pomocą których można wykonać aktualizację istniejących danych. W architekturze REST różnią się one semantyką:
* **`PUT`** służy do **pełnej podmiany zasobu** (klient musi przesłać wszystkie wymagane pola).
* **`PATCH`** służy do **częściowej modyfikacji** (klient przesyła tylko te pola, które chce zmienić).

#### Metoda `PUT`

```python
@app.put("/books/{book_id}")
def update_book(book_id: int, book: Book):
    if book_id not in books:
        raise HTTPException(status_code=404, detail="Książka nie została znaleziona")

    books[book_id] = book.model_dump()
    return {
        "message": "Książka została zaktualizowana",
        "book": books[book_id]
    }
```

#### Metoda `PATCH`

Użycie `exclude_unset=True` w metodzie `model_dump()` sprawia, że aktualizowane są wyłącznie te pola, które klient faktycznie przekazał w żądaniu.

```python
@app.patch("/books/{book_id}")
def partially_update_book(book_id: int, book_update: BookUpdate):
    if book_id not in books:
        raise HTTPException(status_code=404, detail="Książka nie została znaleziona")

    update_data = book_update.model_dump(exclude_unset=True)
    books[book_id].update(update_data)

    return {
        "message": "Książka została częściowo zaktualizowana",
        "book": books[book_id]
    }
```

### Endpoint `DELETE`

Punkt, do którego można przesłać żądanie usunięcia wybranego rekordu.

```python
@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    if book_id not in books:
        raise HTTPException(status_code=404, detail="Książka nie została znaleziona")

    deleted_book = books.pop(book_id)

    return {
        "message": "Książka została usunięta",
        "book": deleted_book
    }
```

---

## Obsługa błędów (`HTTPException`)

W FastAPI klasa `HTTPException` pozwala przerwać obsługę żądania w dowolnym momencie i zwrócić klientowi odpowiedni kod statusu HTTP wraz z komunikatem w formacie JSON.

### 1. Zasób nie istnieje (`404 Not Found`)

Najczęstszy przypadek – klient pyta o zasób, którego nie ma w bazie.

```python
@app.get("/books/{book_id}")
def get_book(book_id: int):
    if book_id not in books:
        raise HTTPException(
            status_code=404,
            detail=f"Książka o ID {book_id} nie istnieje"
        )
    return books[book_id]
```

### 2. Błąd logiki biznesowej lub duplikat (`400 Bad Request` / `409 Conflict`)

Pydantic automatycznie sprawdzi poprawność typów (np. czy `year` jest liczbą całkowitą), ale nie zweryfikuje reguł biznesowych, takich jak zakres lat czy unikalność tytułu.

```python
@app.post("/books", status_code=201)
def create_book(book: Book):
    if book.year < 1450:
        raise HTTPException(
            status_code=400,
            detail="Rok wydania nie może być wcześniejszy niż 1450"
        )

    for existing_book in books.values():
        if existing_book["title"].lower() == book.title.lower():
            raise HTTPException(
                status_code=409,
                detail="Książka o takim tytule już znajduje się w bazie"
            )

    new_id = max(books.keys()) + 1 if books else 1
    books[new_id] = book.model_dump()
    return {"id": new_id, "book": books[new_id]}
```

### 3. Brak uprawnień i własne nagłówki (`401 Unauthorized`)

`HTTPException` przyjmuje opcjonalny parametr `headers`, co bywa wymagane przez standard HTTP m.in. przy mechanizmach uwierzytelniania.

```python
@app.delete("/books/{book_id}")
def delete_book(book_id: int, x_api_key: str | None = Header(default=None)):
    if x_api_key != "tajny-klucz":
        raise HTTPException(
            status_code=401,
            detail="Brak lub nieprawidłowy klucz API",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if book_id not in books:
        raise HTTPException(status_code=404, detail="Książka nie została znaleziona")

    return {"message": "Usunięto", "book": books.pop(book_id)}
```

### 4. Rozbudowany komunikat błędu (struktura JSON)

Parametr `detail` nie musi być zwykłym tekstem – może być słownikiem, co ułatwia obsługę błędów po stronie aplikacji klienckiej (np. frontendu).

```python
raise HTTPException(
    status_code=400,
    detail={
        "error_code": "INVALID_YEAR",
        "message": "Podano nieprawidłowy rok wydania",
        "field": "year"
    }
)
```

## Zadania

1. Stwórz aplikację REST API, która będzie zarządzać domową bazą filmów. Aplikacja powinna przechowywać informacje o filmach takie jak: tytuł, reżyser, opsi, rok premiery, gatunek oraz flagę czy został już obejrzany, dane mają być przechowywane w pamięci aplikacji (np. lista). Aplikacja powinna obsługiwać pełny zestaw operacji CRUD (`GET`, `POST`, `PUT`, `DELETE`) oraz walidację danych wejściowych (np. przez bibliotekę [`Pydantic`](https://pydantic.dev/docs/validation/dev/get-started/)). Dodaj możliwość wyszukiwania i filtrowania za pomocą parametrów zapytania (np. `ET /movies?director=Nolan&watched=false`), zapewnij obsługę błędów wraz z odpowiednimi komunikatami.