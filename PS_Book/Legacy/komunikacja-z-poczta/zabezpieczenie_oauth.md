# Zabezpieczenie OAuth

OAuth 2.0 (Open Authorization 2.0) to standardowy protokół autoryzacji, który pozwala aplikacji uzyskać ograniczony dostęp do zasobów użytkownika na innym serwerze (np. koncie e-mail, API) bez konieczności podawania hasła. Zamiast hasła aplikacja otrzymuje krótkotrwały token dostępu (access token), który ma określony zakres uprawnień (scopes) i czas ważności. Dzięki temu użytkownik może cofnąć dostęp w dowolnym momencie, a aplikacja nigdy nie zna prawdziwego hasła.

Każda dostawca usług pocztowych ma inne wymogi dotyczące uzyskania dostępu przez OAuth2. Przed połączeniem aplikacji z wybraną skrzynką pocztową najlepiej zapoznać się z dokumentacją dostawcy.

## Zastosowanie dla Gmail

Przygotowanie środowiska

```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2
```

Przed połączeniem aplikacji z kontem Gmail należy wykonać następujące kroki:
1. Stworzenie projektu w Google Cloud Console.
2. włączenie Gmail API.
3. Skonfigurowanie OAuth2 (zgody i zezwolenia).
4. Utworzenie OAuth Client ID.
5. Pobranie credentials.json i dołączenie do projektu.

#### Przykładowy kod

```python
import os, base64, smtplib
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
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())
    return creds.token

def send_gmail_oauth2(to_addr: str, subject: str, body: str):
    email = "twoj@gmail.com"  # adres, na który się autoryzowałeś
    access_token = get_gmail_access_token()
    auth_string = base64.b64encode(
        f"user={email}\x01auth=Bearer {access_token}\x01\x01".encode()
    ).decode()

    msg = EmailMessage()
    msg["From"] = email
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        code, resp = server.docmd("AUTH", f"XOAUTH2 {auth_string}")
        if code != 235:
            raise Exception(f"Auth failed: {code} {resp}")
        server.send_message(msg)
        print("Wysłano przez Gmail + OAuth2")
```

## Zastosowanie dla Microsoft 365 / Outlook

Przygotowanie środowiska
```bash
pip install msal
```

Przed połączeniem aplikacji z kontem Outlook należy wykonać następujące kroki:
1. Zarejestruj aplikację w Azure Enter ID
2. Dodaj odpowiednie uprawnienia 
3. Pobrać client credentials

#### Przykładowy kod

```python
import msal
import smtplib
import base64
from email.message import EmailMessage

CLIENT_ID = "twoj-client-id"
TENANT_ID = "twoj-tenant-id"  # lub "common"
SCOPES = ["https://outlook.office.com/SMTP.Send"]

app = msal.PublicClientApplication(
    CLIENT_ID,
    authority=f"https://login.microsoftonline.com/{TENANT_ID}"
)

def get_outlook_token() -> str:
    accounts = app.get_accounts()
    result = None
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
    if not result:
        # Interaktywny login (otworzy przeglądarkę)
        result = app.acquire_token_interactive(scopes=SCOPES)
    if "access_token" not in result:
        raise Exception(result.get("error_description"))
    return result["access_token"]

def send_outlook_oauth2(from_email: str, to_addr: str, subject: str, body: str):
    token = get_outlook_token()
    auth_string = base64.b64encode(
        f"user={from_email}\x01auth=Bearer {token}\x01\x01".encode()
    ).decode()

    msg = EmailMessage()
    msg["From"] = from_email
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP("smtp.office365.com", 587) as server:
        server.starttls()
        code, resp = server.docmd("AUTH", f"XOAUTH2 {auth_string}")
        if code != 235:
            raise Exception(f"Auth failed: {code} {resp}")
        server.send_message(msg)
        print("Wysłano przez Outlook + OAuth2")
```