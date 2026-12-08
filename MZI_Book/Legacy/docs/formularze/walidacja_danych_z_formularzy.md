# Formularze – walidacja i przetwarzanie danych

Dane pozyskiwane z formularzy i eksportowane do dowolnego formatu należy traktować jako dane niezaufane. W zależności od zastosowanych zabezpieczeń po stronie formularza, w przesyłanych rekordach mogą pojawić się złośliwe ciągi znaków, prowadzące do ataków typu *Injection* (np. SQL Injection, XSS czy CSV/Formula Injection).

Rekomendowanym rozwiązaniem jest zdefiniowanie ścisłego schematu danych (walidatora) i przepuszczenie przez niego całego zbioru przed zapisaniem go w bazie danych lub poddaniem dalszej analizie.

## Narzędzia do walidacji danych

1. **Python + Pydantic** – walidacja rekord po rekordzie. Rozwiązanie optymalne w sytuacjach, gdy wymagane są precyzyjne komunikaty o błędach, automatyczna konwersja typów (np. `str` na `int` lub `datetime`) oraz weryfikacja formatów (adresy e-mail, wyrażenia regularne, zakresy liczbowe).
2. **Pandas + Pandera** – walidacja całych struktur tabelarycznych (`DataFrame` w Pandas). Rozwiązanie preferowane przy dużych zbiorach danych, gdy oprócz poprawności typów wymagane jest sprawdzenie reguł na poziomie całych kolumn (np. unikalność identyfikatorów, brak duplikatów, dopuszczalny odsetek wartości pustych).

## Typowe problemy przy eksporcie danych

W przypadku eksportu danych z narzędzi takich jak Google Forms należy zwrócić uwagę na następujące kwestie:

* **Nagłówki kolumn:** Zamiast ustandaryzowanych kluczy zwracane są pełne treści pytań (np. `"Podaj swój adres e-mail (wymagane)"`). Zaleca się mapowanie ich na przewidywalne nazwy techniczne (np. `email`).
* **Pola wielokrotnego wyboru (checkboxy):** Eksportowane są jako jeden ciąg znaków rozdzielony przecinkami (np. `"Python, JavaScript, SQL"`). Wymaga to rozbicia na listę (`split(", ")`), przy czym należy zachować ostrożność w przypadku opcji zawierających przecinki w swojej treści.
* **Formaty dat i liczb:** Zależą od ustawień regionalnych arkusza (np. `08.12.2026` względem `12/08/2026`, przecinek zamiast kropki jako separator dziesiętny).
* **Białe znaki i puste pola:** Użytkownicy często pozostawiają nadmiarowe spacje na początku lub końcu ciągu (np. `"jan@firma.pl "`), a brak odpowiedzi jest często reprezentowany jako pusty ciąg znaków `""` zamiast wartości `null` / `None`.
* **CSV Injection (Formula Injection):** Wprowadzenie przez użytkownika ciągu rozpoczynającego się od znaków `=`, `+`, `-`, `@` (a według wytycznych OWASP również znaku tabulacji `\t` oraz powrotu karetki `\r`), np. `=HYPERLINK(...)` lub `+cmd|...`, może skutkować wykonaniem kodu po otwarciu pliku w arkuszu kalkulacyjnym (np. MS Excel). Walidator powinien wykrywać takie wpisy lub poddawać je sanityzacji (w środowiskach produkcyjnych często stosuje się poprzedzenie takiego ciągu apostrofem `'`, aby nie blokować poprawnych wypowiedzi zaczynających się np. od myślnika).

## Przykłady implementacji

### Python + Pydantic

> **Uwaga:** Wykorzystanie typu `EmailStr` wymaga zainstalowania dodatkowej zależności: `pip install "pydantic[email]"`.

Poniższy skrypt wczytuje plik CSV z Google Forms, mapuje kolumny, usuwa nadmiarowe białe znaki, weryfikuje dane pod kątem CSV Injection oraz rozdziela rekordy poprawne od błędnych:

```python
import csv
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, ValidationError

class FormResponse(BaseModel):
    # Automatyczne usuwanie białych znaków z początku i końca pól tekstowych
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    age: int = Field(ge=18, le=120)
    skills: list[str]
    comment: str | None = None

    # Rozbicie wartości z pól wielokrotnego wyboru na listę
    @field_validator("skills", mode="before")
    @classmethod
    def split_skills(cls, v: str) -> list[str]:
        if not v:
            return []
        return [item.strip() for item in v.split(",") if item.strip()]

    # Ochrona przed CSV Injection i obsługa pustych ciągów znaków
    @field_validator("comment", mode="before")
    @classmethod
    def sanitize_comment(cls, v: str | None) -> str | None:
        if not v or not v.strip():
            return None
        cleaned = v.strip()
        if cleaned.startswith(("=", "+", "-", "@", "\t", "\r")):
            raise ValueError("Wykryto potencjalny atak CSV Injection")
        return cleaned

# Mapowanie surowych nagłówków z Google Forms na pola modelu
COLUMN_MAP = {
    "Twój e-mail": "email",
    "Ile masz lat?": "age",
    "Jakie technologie znasz?": "skills",
    "Dodatkowe uwagi": "comment",
}

valid_rows = []
errors = []

with open("odpowiedzi.csv", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row_num, raw_row in enumerate(reader, start=2):
        mapped = {COLUMN_MAP[k]: v for k, v in raw_row.items() if k in COLUMN_MAP}
        try:
            valid_rows.append(FormResponse(**mapped))
        except ValidationError as e:
            errors.append((row_num, e.errors()))

print(f"Rekordy poprawne: {len(valid_rows)}, Błędne: {len(errors)}")
```

### Pandas + Pandera

Praca z biblioteką Pandas zazwyczaj dzieli się na dwa etapy:
* Eksploracja oraz wstępne czyszczenie typowych anomalii w danych formularzowych.
* Walidacja schematu przy użyciu biblioteki Pandera, która pełni rolę analogiczną do Pydantic, lecz operuje na całych strukturach `DataFrame`.

```python
import pandas as pd
import pandera.pandas as pa

# 1. Wczytanie danych (np. ze zbiorów ankietowych OSMI lub Stack Overflow)
df = pd.read_csv("ankieta.csv")

# 2. Normalizacja tekstu (częsty problem w polach otwartych)
df["email"] = df["email"].str.strip().str.lower()

# 3. Bezpieczna konwersja typów (błędne wpisy tekstowe zostaną zamienione na NaN)
df["age"] = pd.to_numeric(df["age"], errors="coerce")

# 4. Rozbicie pól wielokrotnego wyboru (np. "Python;SQL;Docker") na kolumny binarne (0/1)
skills_dummies = df["skills"].str.get_dummies(sep=";")
df = pd.concat([df, skills_dummies], axis=1)

# 5. Walidacja całej tabeli za pomocą biblioteki Pandera
schema = pa.DataFrameSchema({
    "email": pa.Column(
        str,
        pa.Check.str_matches(r"^[\w\.\+-]+@[\w\.-]+\.\w+$"),
        unique=True
    ),
    "age": pa.Column(float, pa.Check.in_range(18, 120), nullable=False),
    "comment": pa.Column(
        str,
        # Parametr na=False zapobiega wystąpieniu błędu TypeError dla wartości NaN
        pa.Check(lambda s: ~s.str.startswith(("=", "+", "-", "@", "\t", "\r"), na=False)),
        nullable=True
    ),
})

try:
    # Parametr lazy=True zbiera wszystkie błędy zamiast przerywać walidację na pierwszym
    validated_df = schema.validate(df, lazy=True)
except pa.errors.SchemaErrors as err:
    # Zestawienie wierszy i kolumn, które nie spełniły założeń schematu
    print(err.failure_cases)
```