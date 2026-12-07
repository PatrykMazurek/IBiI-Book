from datetime import datetime, timezone, timedelta
from typing import Annotated
import uvicorn
import jwt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

SECRET_KEY = "Tajny_klucz_do_szyfrowania"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

app = FastAPI()

oauth_schema = OAuth2PasswordBearer(tokenUrl="token")

FAKE_USER_DB = {"Jak":"tajnehaslo123"}

def create_access_token(data: dict, expires_delta: timedelta) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp":expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/login")
async def login_user(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    stored_passwd = FAKE_USER_DB.get(form_data.username)

    if not stored_passwd or stored_passwd!= form_data.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Błędny logi lub hasło",
            headers={"WWW-Authenticate": "Bearer"}
        )
    access_token = create_access_token(
        data={"sub": form_data.username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/me")
async def read_current_user(token: Annotated[str, Depends(oauth_schema)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Nieprawidłowy token")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token wygasł lub jest błędny")

    return {"zalogowany_jako": username}

if __name__=="__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, ssl_keyfile="cert/server.key", ssl_certfile="cert/server.crt")