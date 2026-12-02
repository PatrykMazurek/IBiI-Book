# Bazy danych w Pandas

Praca z bazą danych w bibliotece Pandas sprowadzone w zasadzie do trzech kroków: połączenie z bazą danych, pobranie danych i zapisanie do DataFrame i ewentualne zapisanie danych spowrotem. Do połączenia z wybraną bazą danych będziemy potrzebować dodatkowych bibliotek np `SQLAlchemy` lub `sqlite3`.

## SQLite

W języku Python biblioteka `sqlite3` jest wbudowana w środowisko więc nie trzeba nic doinstalowywać. 

Przykład połączenia i zapisania i pobrania danych z bazy SQLite
```python
import sqlite3
import pandas as pd

# 1. Połączenie z plikiem bazy (jeśli plik nie istnieje, zostanie utworzony)
with sqlite3.connect("moja_baza.db") as conn:
    
    # Zapis DataFrame do nowej tabeli
    df_nowy = pd.DataFrame({
        "imie": ["Jan", "Anna"],
        "wiek": [28, 34]
    })
    df_nowy.to_sql("uzytkownicy", conn, if_exists="replace", index=False)

    # Odczyt danych z tabeli do DataFrame
    df = pd.read_sql_query("SELECT * FROM uzytkownicy WHERE wiek > ?", conn, params=(25,))

print(df)
```

Powyższy przykład przedstawia połączenie z bazą danych i zapisanie danych z ramki danych do bazy.

## SQLAlchemy

Korzystając z biblioteki `SQLAlchemy` na początku musimy dodać odpowiedni sterowniki do bazy danych. 

### Odczytywanie danych z bazy
```python
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("sqlite:///moja_baza.db")

zapytanie = "SELECT * FROM klienci WHERE miasto = :miasto"

with engine.connect() as conn:
    df = pd.read_sql(zapytanie, conn, params={"miasto": "Katowice"})

print(df.head())
```

### Zapisywanie danych

```python
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("sqlite:///moja_baza.db")

with engine.begin() as conn:
    df.to_sql( 
        name="klienci_katowice",
        con=conn,
        if_exists="replace",  # 'fail' (błąd), 'replace' (nadpisz), 'append' (dopisz)
        index=False           # nie zapisuj domyślnego indeksu 0, 1, 2... jako kolumny
    )
```