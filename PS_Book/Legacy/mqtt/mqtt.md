# MQTT

Do tej pory głównie przedstawiana była komunikacja request–response (np. HTTP/REST). 
W świecie IoT i systemów rozproszonych często wygodniejsze jest podejście publish–subscribe.
Jednym z najpopularniejszych protokołów do tego jest MQTT – lekki protokół wykorzystywany m.in. przez urządzenia IoT, czujniki, mikrokontrolery.

**MQTT** - prosty, lekki protokół działający na TCP, zaprojektowany do urządzeń o małych zasobach sprzętowych (czujnik temperatury). 

**Broker MQTT** - punkt pośredniczący w komunikacji, urządzenie (czujnik) publikuje wiadomość na określonym temacie (topic). Inne urządzenia (serwer) subskrybują tematy i dostają wiadomości gdy się pojawią. Zaleta urządzenia nie muszą się znać nawzajem, wykonują tylko komunikację z brokerem. 

## Przygotowanie środowiska

W języku Python można zainstalować bibliotekę `paho-mqtt`, która służy do publikowania i subskrybowania tematów w MQTT.
```bash
pip3 install paho-mqtt
```

### lokalna instalacja brokera

w środowisku Linuź można zainstalować brokera wiadomości MQTT poleceniem:
```bash
sudo apt-get install mosquitto
instalacja klienta
sudo apt-get install mosquitto-clients
```
Cały proces instalacji wraz z odpowiednimi uprawnieniami został opisany [tutaj](https://www.atlantic.net/dedicated-server-hosting/how-to-install-mosquitto-mqtt-server-on-ubuntu-24-04/)

### Środowisko Docker

Innym rozwiązaniem jest skorzystanie ze środowiska Docker
```yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2
    container_name: mosquitto_broker
    restart: unless-stopped
    ports:
      - "1883:1883"   # Standardowy port MQTT
      - "8883:8883"   # Port TLS/SSL MQTT
      - "9001:9001"   # WebSockets (opcjonalnie, np. dla aplikacji webowych)
    volumes:
      - ./mosquitto.conf:/mosquitto/config/mosquitto.conf:ro
      - mosquitto_data:/mosquitto/data
      - mosquitto_log:/mosquitto/log
volumes:
  mosquitto_data:
    driver: local
  mosquitto_log:
    driver: local
```

## Konfiguracja MQTT

MQTT pozwala na tworzenie konfiguracji dla odpowiedniej izolacji środowiska i tworzenia odpowiednich reguł, w tym celu można stworzyć plik ACL (Access Control List). Przykład plik `acl.conf`

1. **Deklaracja użytkownika administracyjnego (ADMIN)**

    Administrator ma pełen dostęp do wszystkich tematów (topic) oraz statystyk brokera (`$SYS`).

```bash
user admin
topic read #      # Dostęp do odczytu ze WSZYSTKICH topiców
topic write #     # Dostęp do zapisu na WSZYSTKIE topic'i
```

2. **Deklaracja dla użytkowników kontrolera (CONTROLLER/DASHBOARD)**

    Kontroler może monitorować wszystkie dane statusowe i wysyłać komendy do wszystkich urządzeń.

```bash
user controller
# Może subskrybować wszystkie dane i statusy LWT
topic read data/#
topic read tele/#
# Może odczytywać podstawowe statystyki brokera (opcjonalnie, $SYS)
topic read $SYS/broker/version
topic read $SYS/broker/messages/sent
# Może wysyłać komendy do WSZYSTKICH urządzeń (np. cmd/dev_001/set, cmd/dev_002/set)
topic write cmd/#
```

3. **Deklaracja dla grup urządzeń (IZOLACJA)** 
    
    Używając wzorców Mosquitto (`%c - client ID`) możemy wymusić, aby każdy urządzenie mogło komunikować się tylko ze swoimi dedykowanymi tematami. Można to zastosowaćdo wszystkich, którzy nie posiadają roli "Administrator". Domyślne zasady dla urządzeń (np. dev_001, dev_002).
    
    `%c` - Zastąpione przez ID klienta (jeśli istnieje) 

    `%u` - Zastąpione przez nazwę użytkownika (wymagane uwierzytelnienie)

```bash
pattern read cmd/%u/set
# Umożliwia użytkownikowi '%u' (np. 'dev_001') subskrypcję TYLKO na topic komend przeznaczony dla niego (cmd/dev_001/set).
# Zapobiega subskrypcji np. 'cmd/dev_002/set'.

pattern write data/%u/status
# Umożliwia użytkownikowi '%u' (np. 'dev_001') publikację TYLKO na topic statusowy, który sam nadzoruje (data/dev_001/status).
# Zapobiega publikacji np. na 'data/dev_002/status' czy 'cmd/dev_002/set'.

pattern write tele/%u/connection
# Umożliwia publikację LWT na dedykowany topic LWT (tele/dev_001/connection).

# Opcjonalne: Pełne zablokowanie dostępu do reszty topiców
# pattern read #             # Zabronione!
# pattern write #            # Zabronione!
```

Zawsze definiuj uprawnienia dla konkretnych użytkowników (user X) lub użyj "pattern" dla precyzji.

W praktyce, jeśli nie zezwoliłeś na nic, to jest zabronione. Powyższe `pattern` są wystarczające do izolacji, zakładając, że użytkownicy `admin` i `controller` mają już swoje, bardziej liberalne, definicje

## Przykładowa implementacja

### Subskrybent

Poniższy przykład przedstawia jak zaimplementować komunikację z brokerem, nasłuchując na konkretnym temacie (topic) i wypisuje każdą przychodzącą wiadomość. 
```python
import time
import paho.mqtt.client as mqtt

BROKER = "localhost" # zamienić na inny adres 
PORT = 1883
TOPIC = "mordeczka/test/wiadomosci" # dowolny inny temat (topic)

def on_connect(client, userdata, flags, reason_code, properties):
    client.subscribe(TOPIC)

def on_message(client, userdata, msg):
    print(f"Odebrano: {msg.payload.decode('utf-8')}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, 1883, keepalive=60)

client.loop_start()
print("Nasłuchuję przez 10 sekund...")
time.sleep(10)

client.loop_stop()
client.disconnect()
print("Koniec nasłuchiwania.")
```

### Publisher

Poniższy skrypt przedstawia, jak można wysyłać wiadomości na wybrany temat. 

```python
import time
import paho.mqtt.client as mqtt

BROKER = "localhost" # zamienić na inny adres 
PORT = 1883
TOPIC = "mordeczka/test/wiadomosci" # dowolny inny temat (topic)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect(BROKER, PORT, keepalive=60)

# Uruchamiamy wątek w tle, który obsługuje sieć i potwierdzenia
client.loop_start()

try:
    for i in range(1, 6):
        wiadomosc = f"Siema! Wiadomość numer {i}"
        info = client.publish(TOPIC, wiadomosc, qos=1)
        info.wait_for_publish()  # Czekamy na potwierdzenie wysłania
        print(f"Wysłano: {wiadomosc}")
        time.sleep(2)
finally:
    client.loop_stop()
    client.disconnect()
    print("Rozłączono.")
```

### Zachowanie stanu urządzenia

W sytuacji, kiedy urządzenie lub aplikacja nagle straci połączenie z brokerem MQTT, system posiada mechanizm **LWT (Last Will and Testament, czyli „ostatnia wola i testament”)**, za pomocą którego można przekazać pozostałym aplikacją, że urządzenie straciło połączenie. 

Przed samym połączenie wymagane wywołanie metody `client.wii(set()`, które trafia do brokera na samym początku i przechowywana jest przez całą sesje.

```python
client.will_set(
    topic=STATUS_TOPIC,
    payload="OFFLINE",
    qos=1,
    retain=True
)
```



[//]: # (### Szyfrowania połączeń )

[//]: # ()
[//]: # (MQTT pozwala na zastosowanie szyfrowania za pomocą SSL/TLS &#40;tzw. MQTTS&#41;, w bibliotece `paho-mqtt` wystarczy zmienić port na odpowiedni &#40;np. 8883&#41; i wywołać metodę `client.tls_set&#40;&#41;` przed połączeniem. Konfiguracja zależy od broker, z którym będzie wykonywana komunikacja.)

[//]: # (1. **Broker z zaufanym certyfikatem &#40;np. HiveMQ Cloud, EMQX, Let's Encrypt&#41;** )

[//]: # ()
[//]: # (    Jeżeli broker używa zaufanych certyfikatów podpisanych przez publiczny urząd certyfikacji &#40;CA&#41;, Python sam go zweryfikuje na podstawie certyfikatów systemowych.)

[//]: # ()
[//]: # (```python)

[//]: # (import ssl)

[//]: # (import paho.mqtt.client as mqtt)

[//]: # ()
[//]: # (BROKER = "broker.emqx.io")

[//]: # (PORT = 8883  # Standardowy port dla MQTT over TLS)

[//]: # ()
[//]: # (client = mqtt.Client&#40;mqtt.CallbackAPIVersion.VERSION2&#41;)

[//]: # ()
[//]: # (# Włączenie TLS z domyślnymi certyfikatami systemu)

[//]: # (client.tls_set&#40;tls_version=ssl.PROTOCOL_TLS_CLIENT&#41;)

[//]: # ()
[//]: # (client.connect&#40;BROKER, PORT, keepalive=60&#41;)

[//]: # (client.loop_start&#40;&#41;)

[//]: # ()
[//]: # (client.publish&#40;"mordeczka/test/ssl", "Zaszyfrowana wiadomość!", qos=1&#41;)

[//]: # ()
[//]: # (client.loop_stop&#40;&#41;)

[//]: # (client.disconnect&#40;&#41;)

[//]: # (```)

[//]: # ()
[//]: # (2. **Własny broker &#40;Własny CA&#41;**)

[//]: # ()
[//]: # (    W sytuacji, kiedy uruchomiony jest własny broker z certyfikatem &#40;CA&#41;, należy podać ścieżkę do pliku `.cert`. )

[//]: # ()
[//]: # (```python)

[//]: # (client.tls_set&#40;ca_certs="sciezka/do/mosquitto.org.crt"&#41;)

[//]: # (client.connect&#40;"test.mosquitto.org", 8883, keepalive=60&#41;)

[//]: # (```)


## Zadania

Poniższe zadania najlepiej rozwiązywać w grupach 2-3, osobowych.

1. Zadaniem jest stworzenie systemu do zbierania danych telemetrycznych z czujników i urządzeń znajdujących się w szklarni (lub kilku strefach uprawowych) oraz do ich centralnego monitorowania i sterowania. System powinien umożliwiać nie tylko odbiór pomiarów, ale również wykrywanie stanu online/offline urządzeń, generowanie alertów przy przekroczeniu bezpiecznych wartości oraz wysyłanie komend sterujących. Wszystkie komunikaty muszą być przesyłane w formacie JSON.

   Każde urządzenie lub czujnik powinno co pięć–dziesięć sekund publikować dane telemetryczne (np. temperaturę powietrza, wilgotność gleby, natężenie światła, poziom CO₂ lub status pompy/wentylatora) na temat farm/{strefa}/device/{id_urzadzenia}/telemetry. Przy nawiązywaniu połączenia z brokerem program musi ustawić Last Will and Testament (LWT), dzięki czemu w przypadku nieoczekiwanego rozłączenia broker automatycznie opublikuje informację o przejściu urządzenia w stan offline. Status urządzenia powinien być publikowany jako wiadomość retained na temacie farm/{strefa}/device/{id_urzadzenia}/status, aby nowo podłączone aplikacje od razu znały aktualny stan. 

   Urządzenia muszą również nasłuchiwać na temacie komend (.../command) i reagować na podstawowe polecenia, takie jak włączenie lub wyłączenie w zależności od urządzenia.
   
   Przygotuj program pośredni (agregator), który subskrybuje dane ze wszystkich urządzeń z wykorzystaniem wildcardów. Program ten powinien utrzymywać aktualną wiedzę o każdym urządzeniu – jego identyfikator, przynależność do strefy, ostatnie pomiary oraz stan online/offline. Stan offline musi być wykrywany zarówno na podstawie Last Will and Testament (LWT), jak i poprzez timeout (brak telemetrii przez określony czas, np. 20–30 sekund). Na podstawie zebranych informacji agregator publikuje ujednolicony status urządzenia. W przypadku przekroczenia zdefiniowanych progów (np. zbyt wysokiej temperatury, zbyt niskiej wilgotności gleby lub zbyt wysokiego poziomu CO₂) wysyła odpowiednie komendy do urządzeń i publikuje alerty na odpowiednim temacie.
      
   Ostatnim elementem systemu jest główna aplikacja monitorująca, która zbiera informacje o aktualnym stanie wszystkich urządzeń ze wszystkich stref i prezentuje je w czytelny sposób. Aplikacja powinna umożliwiać również wysyłanie komend do wybranych urządzeń. Wiadomości statusowe i alerty powinny być przesyłane z wyższym poziomem QoS niż zwykła telemetria.


## literatura

{% embed url="https://python.plainenglish.io/mqtt-in-python-12d4fdf1dca0" %}
{% embed url="https://www.hivemq.com/blog/implementing-mqtt-in-python/" %}
{% embed url="https://medium.com/@fatmabeyzaaydogan/getting-started-with-mqtt-in-python-threads-and-json-in-action-a736c3dbc952" %}
{% embed url="https://www.emqx.com/en/blog/how-to-use-mqtt-in-python" %}

[//]: # (https://www.emnify.com/blog/guide-iot-protocols?utm_term=&utm_campaign=sea-en-eur-dsa-nb-dsa_blog%7Cglossary%7Crow&utm_source=google&utm_medium=cpc&hsa_acc=2901734809&hsa_cam=18796424820&hsa_grp=141772873806&hsa_ad=699103864780&hsa_src=g&hsa_tgt=dsa-1462403292929&hsa_kw=&hsa_mt=&hsa_net=adwords&hsa_ver=3&gad_source=1&gad_campaignid=18796424820&gbraid=0AAAAApCY7ZZkK-Z1UZ21aMfLb4K-IX_4e&gclid=Cj0KCQiA2rTYBhDKARIsAG12UalYdpij4HDpkz5AI_mBi1UrpRUHEvmXei29AbczbXIe6jVCxoqNQ-0aApJWEALw_wcB)