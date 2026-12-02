# Bazy danych

W języku Python do komunikacji z relacyjnymi bazami danych często stosuje się bibliotekę `SQLAlchemy` (poniższe przykłady korzystają ze składni wersji **SQLAlchemy 2.0+**). Sama biblioteka stanowi warstwę abstrakcji, dlatego do połączenia z konkretnym silnikiem bazodanowym wymagany jest odpowiedni sterownik (*driver*).

## Przygotowanie środowiska

Poza podstawową instalacją biblioteki należy zainstalować sterownik odpowiedni dla wybranej bazy danych (dla SQLite sterownik jest wbudowany w standardową bibliotekę Pythona).

```bash
pip install sqlalchemy

# Przykładowe sterowniki (wybierz ten dla swojej bazy):
pip install psycopg2-binary   # PostgreSQL
pip install pymysql           # MySQL / MariaDB
```

## Połączenie z bazą danych

Punktem początkowym w SQLAlchemy jest obiekt `Engine`, który zarządza pulą połączeń (*connection pool*). Połączenie można utworzyć poprzez wywołanie funkcji `create_engine()` z odpowiednim adresem URL (*connection string*).

### Format URL połączenia

```text
dialekt+sterownik://użytkownik:hasło@host:port/nazwa_bazy
```

### Przykłady połączeń

Parametr `echo=True` włącza logowanie wszystkich generowanych zapytań SQL w konsoli, co jest bardzo pomocne podczas nauki i debugowania.

```python
from sqlalchemy import create_engine

# SQLite (plik lokalny)
engine_sqlite = create_engine("sqlite:///moja_baza.db", echo=True)

# PostgreSQL
engine_pg = create_engine("postgresql+psycopg2://user:haslo@localhost:5432/moja_baza")

# MySQL
engine_mysql = create_engine("mysql+pymysql://user:haslo@localhost:3306/moja_baza")
```

## Tworzenie zapytań

Biblioteka SQLAlchemy umożliwia pracę na dwa główne sposoby:
* **SQLAlchemy Core / surowy SQL** – pozwala na pisanie standardowych zapytań SQL (za pomocą `text()`) lub budowanie ich przy użyciu *SQL Expression Language*. Wiąże się z większą ilością kodu, ale zapewnia pełną kontrolę nad wykonywanymi zapytaniami.
* **SQLAlchemy ORM (Object-Relational Mapping)** – mapuje tabele bazodanowe na klasy Pythona. To wygodny i czytelny sposób pracy z danymi, który abstrahuje pisanie surowego SQL-a (choć wciąż pozwala na podgląd i optymalizację generowanych zapytań).

## SQLAlchemy Core

W poniższych przykładach wykorzystujemy funkcję `db.text()`, która pozwala na wykonywanie czystych zapytań SQL z zachowaniem mechanizmów bezpieczeństwa biblioteki.

### Tworzenie tabeli

Gdy mamy już utworzony obiekt `Engine`, możemy przejść do utworzenia tabeli w bazie danych:

```python
import sqlalchemy as db

def create_table():
    query = db.text(
        "CREATE TABLE IF NOT EXISTS books ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT,"
        "title VARCHAR(200) NOT NULL,"
        "author VARCHAR(100) NOT NULL,"
        "publisher VARCHAR(100) NOT NULL,"
        "year INTEGER NOT NULL,"
        "pages INTEGER NOT NULL)"
    )

    with engine_sqlite.begin() as connection:
        connection.execute(query)
    print("Utworzono tabelę.")
```

Powyższa funkcja utworzy tabelę `books` (jeśli jeszcze nie istnieje) na podstawie podanej składni języka SQL.

### Wstawianie danych do tabeli

Poniższa funkcja wstawia nowy rekord do tabeli. Zastosowanie parametrów nazwanych (np. `:title`) chroni aplikację przed atakiem typu **SQL Injection**.

```python
import sqlalchemy as db

def add_book(title, author, publisher, year, pages):
    query = db.text(
        "INSERT INTO books (title, author, publisher, year, pages) "
        "VALUES (:title, :author, :publisher, :year, :pages)"
    )

    params = {
        "title": title,
        "author": author,
        "publisher": publisher,
        "year": year,
        "pages": pages,
    }

    with engine_sqlite.begin() as conn:
        result = conn.execute(query, params)
        book_id = result.lastrowid
        print(f"Dodano książkę o ID: {book_id}")

    return book_id
```

### Wyszukiwanie

Poniższa funkcja przedstawia sposób na pobranie wszystkich rekordów z tabeli. Przy operacjach wyłącznie odczytu dobrą praktyką jest użycie `connect()` zamiast `begin()`.

```python
import sqlalchemy as db

def get_all_books():
    with engine_sqlite.connect() as conn:
        result = conn.execute(db.text("SELECT * FROM books"))
        books = result.all()

    for book in books:
        print(book.id, book.title, book.author, book.publisher, book.year, book.pages)

    return books
```

### Aktualizowanie rekordów

Poniższa funkcja pozwala na aktualizację wybranego rekordu w bazie danych.

```python
import sqlalchemy as db

def update_book(book_id, title, author, publisher, year, pages):
    query = db.text(
        "UPDATE books "
        "SET title = :title, author = :author, "
        "publisher = :publisher, year = :year, "
        "pages = :pages "
        "WHERE id = :id"
    )
    params = {
        "id": book_id,
        "title": title,
        "author": author,
        "publisher": publisher,
        "year": year,
        "pages": pages,
    }

    with engine_sqlite.begin() as conn:
        result = conn.execute(query, params)
        updated_rows = result.rowcount
    print(f"Zaktualizowano rekordów: {updated_rows}")
```

### Usuwanie rekordów

Przedstawiona funkcja usuwa wybrany rekord z bazy danych na podstawie jego identyfikatora.

```python
import sqlalchemy as db

def delete_book(book_id):
    query = db.text("DELETE FROM books WHERE id = :id")

    with engine_sqlite.begin() as conn:
        result = conn.execute(query, {"id": book_id})
        deleted_count = result.rowcount
        print(f"Usunięte rekordy: {deleted_count}")
```

### Odczytywanie wyników zapytań

| Metoda lub właściwość | Znaczenie |
| :--- | :--- |
| `result.all()` | Pobranie wszystkich rekordów |
| `result.fetchone()` | Pobranie kolejnego rekordu |
| `result.first()` | Pobranie pierwszego rekordu |
| `result.one()` | Pobranie dokładnie jednego rekordu (błąd, jeśli jest 0 lub więcej niż 1) |
| `result.one_or_none()` | Pobranie jednego rekordu lub `None` |
| `result.scalar()` | Pobranie pojedynczej wartości z pierwszej kolumny pierwszego wiersza |
| `result.mappings()` | Dostęp do wyników w formie słowników |
| `result.rowcount` | Liczba rekordów objętych operacją `UPDATE` lub `DELETE` |
| `result.lastrowid` | Identyfikator ostatnio dodanego rekordu (w SQLite) |

## SQLAlchemy ORM

Drugim sposobem pracy z bazą danych jest wykorzystanie podejścia ORM (*Object-Relational Mapping*). Wymaga ono zdefiniowania klasy modelu, która zostanie zmapowana na strukturę tabeli w bazie danych.

### Tworzenie tabeli

Zanim zaczniemy wykonywać operacje na bazie danych, należy utworzyć odpowiednie połączenie oraz fabrykę sesji (`sessionmaker`).

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

engine = create_engine("sqlite:///moja_baza_orm.db", echo=False)
SessionLocal = sessionmaker(bind=engine)
```

Wykorzystując ORM, tabela jest definiowana i tworzona na podstawie klasy dziedziczącej po `DeclarativeBase`:

```python
from sqlalchemy import String, Integer, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Book(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    author: Mapped[str] = mapped_column(String(100), nullable=False)
    publisher: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    pages: Mapped[int] = mapped_column(Integer, nullable=False)

    def __repr__(self):
        return f"{self.id} | {self.title} | {self.author} | {self.publisher} | {self.year} | {self.pages}"

def create_table():
    Base.metadata.create_all(engine)
```

### Dodawanie nowych rekordów

Poniższa funkcja pozwala na dodanie nowej książki do bazy danych. Wywołanie `session.flush()` wysyła zapytanie `INSERT` do bazy przed zakończeniem transakcji, dzięki czemu od razu uzyskujemy dostęp do wygenerowanego `book.id`.

```python
def add_book(title, author, publisher, year, pages):
    with SessionLocal.begin() as session:
        book = Book(
            title=title,
            author=author,
            publisher=publisher,
            year=year,
            pages=pages,
        )
        session.add(book)
        session.flush()
        book_id = book.id
    return book_id
```

### Aktualizacja danych

W sytuacji, gdy chcemy zaktualizować istniejący rekord w bazie danych, możemy pobrać go za pomocą `session.get()` i zmodyfikować jego atrybuty.

```python
def update_book(book_id, title, author, publisher, year, pages):
    with SessionLocal.begin() as session:
        book = session.get(Book, book_id)

        if book is None:
            return 0

        book.title = title
        book.author = author
        book.publisher = publisher
        book.year = year
        book.pages = pages

        return 1
```

### Pobieranie rekordów z bazy danych

Przedstawiona funkcja pozwala na pobranie wszystkich rekordów z bazy danych posortowanych według identyfikatora.

```python
def get_all_books():
    with SessionLocal() as session:
        query = select(Book).order_by(Book.id)
        books = session.scalars(query).all()

        for book in books:
            print(book)
    return books
```

Powyższy schemat jest podstawą do bardziej złożonego filtrowania – na przykład wyszukiwania książek z danego przedziału lat:

```python
def get_books_between_years(min_year, max_year):
    with SessionLocal() as session:
        query = select(Book).where(Book.year.between(min_year, max_year))
        books = session.scalars(query).all()
    return books
```

### Usuwanie rekordów

Poniższa funkcja usuwa wybrany rekord z bazy danych na podstawie jego identyfikatora.

```python
def delete_book(book_id):
    with SessionLocal.begin() as session:
        book = session.get(Book, book_id)

        if book is None:
            return 0
        session.delete(book)
        return 1
```

## Zadania


## Literatura

* [Oficjalna dokumentacja SQLAlchemy 2.0 (Unified Tutorial)](https://docs.sqlalchemy.org/en/20/tutorial/index.html)
* [Mastering SQLAlchemy: A Comprehensive Guide for Python Developers (Medium)](https://medium.com/@ramanbazhanau/mastering-sqlalchemy-a-comprehensive-guide-for-python-developers-ddb3d9f2e829)