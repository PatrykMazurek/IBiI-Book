# Zabezpieczenie OAuth 2.0

**OAuth 2.0** (*Open Authorization 2.0*) to standardowy protokół autoryzacji, który pozwala aplikacji uzyskać ograniczony dostęp do zasobów użytkownika na innym serwerze (np. koncie e-mail, API) bez konieczności podawania hasła. Zamiast hasła aplikacja otrzymuje krótkotrwały token dostępu (*access token*), który ma określony zakres uprawnień (*scopes*) oraz czas ważności. Dzięki temu użytkownik może cofnąć dostęp w dowolnym momencie, a aplikacja nigdy nie zna prawdziwego hasła.

Każdy dostawca usług pocztowych ma inne wymogi dotyczące uzyskania dostępu przez OAuth 2.0. Przed połączeniem aplikacji z wybraną skrzynką pocztową należy zapoznać się z oficjalną dokumentacją dostawcy.

> **Uwaga dotycząca bezpieczeństwa:** Plików z poświadczeniami i tokenami (np. `credentials.json`, `token.json`) **nigdy** nie dodawaj do repozytorium Git. Upewnij się, że zostały dopisane do pliku `.gitignore`.

---

## Zastosowanie dla Gmail

### Przygotowanie środowiska

Zainstaluj wymagane biblioteki do obsługi uwierzytelniania Google OAuth 2.0:

```bash
pip install google-auth google-auth-oauthlib
```

### Konfiguracja po stronie dostawcy

Przed uruchomieniem kodu wykonaj następujące kroki:
1. Utwórz nowy projekt w **Google Cloud Console**.
2. Włącz usługę **Gmail API** w bibliotece API.
3. Skonfiguruj ekran zgody OAuth 2.0 (*OAuth consent screen*) – zdefiniuj uprawnienia oraz dodaj swój adres e-mail jako użytkownika testowego.
4. Utwórz identyfikator klienta OAuth (*OAuth Client ID*) typu **Desktop app**.
5. Pobierz plik `credentials.json` i umieść go w katalogu głównym projektu.

> **Wskazówka (Zasada najmniejszych uprawnień):** Poniższy przykład wykorzystuje zakres `https://mail.google.com/`, który daje pełny dostęp do skrzynki. Jest to wymóg protokołu SMTP w Gmailu. W aplikacjach produkcyjnych, jeśli chcesz jedynie wysyłać wiadomości, lepiej skorzystać z **Gmail REST API** i ograniczyć zakres wyłącznie do `https://www.googleapis.com/auth/gmail.send`.

### Przykładowy kod

```python
import base64
import os
import smtplib
from email.message import EmailMessage
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://mail.google.com/"]
TOKEN_FILE = "token.json"
CREDENTIALS_FILE = "credentials.json"


def get_gmail_access_token() -> str:
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    return creds.token


def send_gmail_oauth2(from_email: str, to_addr: str, subject: str, body: str) -> None:
    access_token = get_gmail_access_token()

    # Format ramki SASL XOAUTH2: znak \x01 to separator ASCII SOH (Start of Heading)
    auth_string = base64.b64encode(
        f"user={from_email}\x01auth=Bearer {access_token}\x01\x01".encode("utf-8")
    ).decode("utf-8")

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        code, resp = server.docmd("AUTH", f"XOAUTH2 {auth_string}")
        if code != 235:
            raise smtplib.SMTPAuthenticationError(code, resp)
        server.send_message(msg)
        print("Wysłano wiadomość przez Gmail + OAuth 2.0")
```

---

## Zastosowanie dla Microsoft 365 / Outlook

### Przygotowanie środowiska

Zainstaluj bibliotekę MSAL (*Microsoft Authentication Library*):

```bash
pip install msal
```

### Konfiguracja po stronie dostawcy

Przed uruchomieniem kodu wykonaj następujące kroki:
1. Zarejestruj nową aplikację w **Microsoft Entra ID** (dawniej Azure AD).
2. W zakładce *API permissions* dodaj delegowane uprawnienie `SMTP.Send` (w ramach Office 365 Exchange Online / Microsoft Graph).
3. W zakładce *Authentication* dodaj platformę typu *Mobile and desktop applications* (np. przekierowanie na `http://localhost`).
4. Skopiuj identyfikatory aplikacji: **Application (client) ID** oraz **Directory (tenant) ID**.

### Przykładowy kod

```python
import base64
import smtplib
from email.message import EmailMessage
import msal

CLIENT_ID = "twoj-client-id"
TENANT_ID = "twoj-tenant-id"  # lub "common" dla kont wielodostępnych / prywatnych
SCOPES = ["https://outlook.office.com/SMTP.Send"]

app = msal.PublicClientApplication(
    CLIENT_ID,
    authority=f"https://login.microsoftonline.com/{TENANT_ID}",
)


def get_outlook_token() -> str:
    accounts = app.get_accounts()
    result = None

    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])

    if not result:
        # Interaktywne logowanie (otworzy okno przeglądarki)
        result = app.acquire_token_interactive(scopes=SCOPES)

    if "access_token" not in result:
        raise RuntimeError(result.get("error_description", "Nie udało się pobrać tokenu."))

    return result["access_token"]


def send_outlook_oauth2(from_email: str, to_addr: str, subject: str, body: str) -> None:
    token = get_outlook_token()

    # Format ramki SASL XOAUTH2: znak \x01 to separator ASCII SOH (Start of Heading)
    auth_string = base64.b64encode(
        f"user={from_email}\x01auth=Bearer {token}\x01\x01".encode("utf-8")
    ).decode("utf-8")

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP("smtp.office365.com", 587) as server:
        server.starttls()
        code, resp = server.docmd("AUTH", f"XOAUTH2 {auth_string}")
        if code != 235:
            raise smtplib.SMTPAuthenticationError(code, resp)
        server.send_message(msg)
        print("Wysłano wiadomość przez Outlook + OAuth 2.0")
```

> **Uwaga dotycząca pamięci podręcznej tokenów:** W przeciwieństwie do przykładu z Gmaila (który zapisuje token w pliku `token.json`), powyższa konfiguracja `msal` przechowuje token wyłącznie w pamięci RAM. Oznacza to, że po każdym ponownym uruchomieniu skryptu wymagane będzie ponowne zalogowanie w przeglądarce (chyba że zastosujesz `SerializableTokenCache`).