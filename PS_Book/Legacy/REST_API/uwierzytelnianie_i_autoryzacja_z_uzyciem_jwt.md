# Uwierzytelnianie i autoryzacja z użyciem JWT

JSON Web Token (JWT) to otwarty standard (RFC 7519) służący do bezpiecznego przekazywania informacji między stronami w postaci kompaktowego obiektu JSON.

## Główne cechy
* **Kompaktowy** – niewielki rozmiar pozwala łatwo przekazywać go w nagłówkach HTTP, parametrach URL oraz ciasteczkach.
* **Samodzielny (self-contained)** – zawiera wszystkie niezbędne informacje o użytkowniku i uprawnieniach.
* **Podpisany lub zaszyfrowany** – dane zawarte w tokenie są chronione kryptograficznie.
* **Szerokie zastosowanie** – standard w REST API, mikroserwisach, OAuth 2.0 i OpenID Connect.

## Struktura JWT

Token składa się z trzech części oddzielonych kropkami (`Header.Payload.Signature`):
1. **Header** – nagłówek zawierający informacje o algorytmie podpisu (np. HS256, RS256, ES256) oraz typie tokenu.
2. **Payload** – przechowuje informacje o użytkowniku i inne dane (np. datę ważności, rolę).
3. **Signature** – podpis kryptograficzny.

## Przykładowe algorytmy podpisu

| Algorytm | Typ                     | Klucz                  | Zalecenie                          |
|----------|-------------------------|------------------------|------------------------------------|
| HS256    | Symetryczny (HMAC)      | Sekret współdzielony   | Dobry dla prostych systemów        |
| RS256    | Asymetryczny (RSA)      | Para kluczy (priv/pub) | Zalecany przy wielu weryfikatorach |
| ES256    | Asymetryczny (ECDSA)    | Para kluczy            | Szybszy, mniejsze klucze           |
| PS256    | Asymetryczny (RSA-PSS)  | Para kluczy            | Nowszy, bezpieczniejszy niż RS256  |

## Przykładowy kod

Przykładowy kod przedstawia tworzenie dwóch tokenów: `access` oraz `refresh`. Zastosowanie dwóch tokenów pozwala na zachowanie większej kontroli nad dostępem do zasobów.

Przed uruchomieniem przykładu zainstaluj wymagane biblioteki:

```bash
pip install fastapi uvicorn pyjwt python-multipart
```

### Podstawowe informacje

```python
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

# W produkcji trzymaj to w pliku .env
SECRET_KEY = "super-tajny-klucz-access"
REFRESH_SECRET_KEY = "inny-super-tajny-klucz-refresh"
ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

app = FastAPI()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Tylko do wersji laboratoryjnej
FAKE_USERS_DB = {"janek": "tajnehaslo123"}

# Prosta "baza" aktywnych refresh tokenów (na produkcji użyj Redis lub bazy SQL)
ACTIVE_REFRESH_TOKENS: set[str] = set()
```

Powyższy fragment kodu przedstawia wymagane importy oraz konfigurację ważności tokenów `access` oraz `refresh`. Większość danych konfiguracyjnych powinna znajdować się w zmiennych środowiskowych lub osobnych plikach. Informacje o użytkownikach, rolach czy tokenach `refresh` powinny być przechowywane w bazie danych.

### Tworzenie tokenów

Poniższy przykład przedstawia funkcję `create_token`, w której tworzony jest token zawierający przekazane informacje. W przykładzie token zawiera nazwę użytkownika, datę wygaśnięcia i typ tokenu.

```python
class RefreshRequest(BaseModel):
    refresh_token: str


def create_token(data: dict, expires_delta: timedelta, secret: str, token_type: str) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire, "type": token_type})
    return jwt.encode(to_encode, secret, algorithm=ALGORITHM)
```

### Pobieranie tokenu

Poniższy przykład przedstawia, jak można uzyskać token. Użytkownik odpytuje endpoint `/token`, przekazując nazwę użytkownika i hasło, a metoda zwraca dwa tokeny: `access` i `refresh`.  
Endpoint `/refresh` odpowiada za odnowienie tokenu `access` po utracie jego ważności. Zabezpieczeniem odnowienia jest posiadanie ważnego tokenu `refresh`.

```python
@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    stored_password = FAKE_USERS_DB.get(form_data.username)
    if not stored_password or stored_password != form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Błędny login lub hasło",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        secret=SECRET_KEY,
        token_type="access",
    )
    refresh_token = create_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
        secret=REFRESH_SECRET_KEY,
        token_type="refresh",
    )

    ACTIVE_REFRESH_TOKENS.add(refresh_token)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@app.post("/refresh")
async def refresh_access_token(body: RefreshRequest):
    token = body.refresh_token

    if token not in ACTIVE_REFRESH_TOKENS:
        raise HTTPException(status_code=401, detail="Refresh token został unieważniony")

    try:
        payload = jwt.decode(token, REFRESH_SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        token_type: str | None = payload.get("type")

        if username is None or token_type != "refresh":
            raise HTTPException(status_code=401, detail="Nieprawidłowy typ tokenu")
    except jwt.InvalidTokenError:
        ACTIVE_REFRESH_TOKENS.discard(token)
        raise HTTPException(status_code=401, detail="Refresh token wygasł lub jest błędny")

    new_access_token = create_token(
        data={"sub": username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
        secret=SECRET_KEY,
        token_type="access",
    )

    return {"access_token": new_access_token, "token_type": "bearer"}
```

### Sprawdzanie tokenów

Endpoint `/me` przedstawia, jak można odczytać dane zawarte w tokenie. Sam token może wykorzystywać podpis symetryczny lub asymetryczny, natomiast dane zawarte w nagłówku i sekcji *payload* są jedynie **kodowane** za pomocą Base64Url, a nie szyfrowane. Oznacza to, że każdy może je odczytać bez znajomości klucza – standardowy JWT zapewnia integralność danych, a nie ich poufność.

Przedstawiona aplikacja zapisuje token `refresh` w pamięci tak, aby użytkownik nie musiał podawać za każdym razem danych do uwierzytelniania. Endpoint `/logout` usuwa token `refresh` z pamięci aplikacji, aby zapewnić większe bezpieczeństwo.

```python
@app.post("/logout")
async def logout(body: RefreshRequest):
    # Usunięcie tokenu z bazy odcina możliwość dalszego odświeżania sesji
    ACTIVE_REFRESH_TOKENS.discard(body.refresh_token)
    return {"msg": "Wylogowano pomyślnie"}


@app.get("/me")
async def read_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None or payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Nieprawidłowy token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token wygasł lub jest błędny")

    return {"zalogowany_jako": username}
```

## Zadania
1. Rozbuduj przedstawiony przykład o obsługę ról. Dodaj użytkowników z rolami: `admin` oraz `user`. Podczas logowania dodaj do tokenu `access` informację o roli użytkownika. Stwórz nowy endpoint (np. `/admin`), do którego dostęp będą mieli tylko użytkownicy z rolą `admin`; pozostali użytkownicy powinni otrzymać błąd `403 Forbidden`.
2. Rozbuduj zadanie 1 o obsługę bazy danych. Zapisz użytkowników i role w bazie danych. Zmodyfikuj endpoint `/token`, aby sprawdzał, czy użytkownik jest zapisany w bazie – jeżeli tak, powinien zwrócić odpowiedni token. W sytuacji, kiedy użytkownik poda błędne dane, endpoint powinien zwrócić błąd `401 Unauthorized`.
3. **(Zadanie dodatkowe)** Dane takie jak hasła nie powinny być przechowywane tekstem jawnym. Zastosuj odpowiednie mechanizmy pozwalające na haszowanie haseł, np. `bcrypt`. Do rozwiązania zadania wykorzystaj bibliotekę `bcrypt` (polecenie `pip install bcrypt`).

## Literatura

{% embed url="https://dokodu.it/blog/python/web/api-autoryzacja-python" %}
{% embed url="https://docs.here.com/identity-and-access-management/docs/python-oauth-token" %}
{% embed url="https://medium.com/@prathameshmalode.2/implementing-and-deploying-a-fastapi-application-51f85c5f3959" %}