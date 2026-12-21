import requests
from requests.auth import HTTPBasicAuth

RABBIT_URL = "http://pmazurek.ddns.net:15672/api"
ADMIN_AUTH = HTTPBasicAuth("admin", "zmien_to_silne_haslo")

users = [175361, 175304,175311,175386,177771,175349,175318,175324,175329,175373,175346,175267,175301,175268,175269,175284,
175315,175369,175325,175379,175364,175382,175345,175363,175347,175377,175337,177833,175381,175277,175352,175351,175282,175359,175275,175358,175283,167657,177772,175365,175299,175292,175295,177821,175334,175302,175374]

for u in users:
    new_user = f"s{u}"
    new_pass = f"h{u}"

    # 1. Utworzenie użytkownika (tags: "administrator", "management" lub "" dla konta tylko do AMQP)
    r_user = requests.put(
        f"{RABBIT_URL}/users/{new_user}",
        auth=ADMIN_AUTH,
        json={"password": new_pass, "tags": "management"},
    )
    r_user.raise_for_status()

    # 2. Nadanie uprawnień do domyślnego vhosta "/" (%2F)
    r_perm = requests.put(
        f"{RABBIT_URL}/permissions/%2F/{new_user}",
        auth=ADMIN_AUTH,
        json={"configure": ".*", "write": ".*", "read": ".*"},
    )
    r_perm.raise_for_status()

    print(f"Użytkownik {new_user} został dodany z uprawnieniami.")