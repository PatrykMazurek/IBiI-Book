# Broker wiadomości (RabbitMQ)

Broker wiadomości (*message broker*) to serwer pośredniczący w przekazywaniu wiadomości. Zamiast wysyłać dane bezpośrednio do odbiorcy, przekazujemy je do brokera (RabbitMQ), skąd odbiorca może je pobrać w dowolnym momencie.

## Idea przekazywania wiadomości

Typowy przepływ wiadomości wygląda następująco:

**Producer -> Exchange -> (Binding) -> Queue -> Consumer**

* **Producer** – aplikacja wysyłająca wiadomość.
* **Exchange** – punkt, do którego trafiają wiadomości od Producera; podejmuje decyzję o przekazaniu ich do odpowiedniej kolejki.
* **Binding** – połączenie między Exchange a kolejką, opierające się na kluczu routingu (*routing key*), czyli tekstowej etykiecie wiadomości.
* **Queue** – kolejka przechowująca wiadomości.
* **Consumer** – aplikacja odbierająca wiadomość.

RabbitMQ obsługuje kilka typów Exchange: `direct`, `topic`, `fanout` i `headers`.

* **Direct** – wiadomość trafia do kolejki tylko wtedy, gdy *routing key* pasuje idealnie.
* **Topic** – pozwala na użycie wzorców (np. `service.*`, `sensor.temp.#`), gdzie `*` zastępuje dokładnie jedno słowo, a `#` zero lub więcej słów. Ma szerokie zastosowanie w IoT i systemach zarządzających.
* **Fanout** – rozsyła wiadomości do wszystkich podpiętych kolejek (działa na zasadzie *broadcast*).
* **Headers** – przekazuje wiadomości na podstawie nagłówków, a nie klucza routingu.

## Instalacja środowiska

Broker wiadomości można uruchomić na kilka sposobów, m.in. instalując go bezpośrednio na systemie operacyjnym:

{% embed url="https://tamrakar-shreyaa.medium.com/install-rabbitmq-server-on-ubuntu-50fc58837bb1" %}
{% embed url="https://www.rabbitmq.com/docs/download" %}

Inną możliwością jest zastosowanie Dockera (`docker-compose.yml`):

```yaml
services:
  rabbitmq:
    image: rabbitmq:4-management
    container_name: rabbitmq
    hostname: rabbitmq # <-- KLUCZOWE: stała nazwa hosta dla bazy Mnesia
    restart: unless-stopped
    ports:
      - "0.0.0.0:5672:5672"
      - "0.0.0.0:15672:15672"
    environment:
      RABBITMQ_DEFAULT_USER: admin
      RABBITMQ_DEFAULT_PASS: zmien_to_silne_haslo
    volumes:
      # Zapis bezpośrednio do folderu ./rabbitmq_data obok pliku compose:
      - ./rabbitmq_data:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "-q", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
```

Aby pracować z RabbitMQ w języku Python, należy zainstalować bibliotekę `pika`:

```bash
pip install pika
```

## Przykładowy kod

Poniższe przykłady przedstawiają podstawową implementację Producera i Consumera.

### Producer

Skrypt wysyła wiadomość do kolejki `Test`. Jeżeli kolejka nie istnieje, zostanie automatycznie utworzona.

```python
import pika

credentials = pika.PlainCredentials("user", "password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host="localhost", # można próbować na pmazurek.ddns.net
        port=5672,
        virtual_host="/",
        credentials=credentials,
    )
)
channel = connection.channel()

channel.queue_declare(queue="Test", durable=True)

message = "testowa wiadomość"

channel.basic_publish(
    exchange="",
    routing_key="Test",
    body=message.encode("utf-8"),
    properties=pika.BasicProperties(
        delivery_mode=pika.DeliveryMode.Persistent
    ),
)

print(f"[x] Wysłano: {message}")
connection.close()
```

### Consumer

Skrypt uruchamia Consumera, który podłącza się do kolejki i oczekuje na wiadomości. Przetwarzanie wymaga ręcznego potwierdzenia odbioru (*acknowledgement*).

```python
import time
import pika


def callback(ch, method, properties, body):
    message = body.decode("utf-8")
    print(f"[x] Odebrano: {message}")
    time.sleep(1)
    print("[x] Zakończono")
    ch.basic_ack(delivery_tag=method.delivery_tag)


credentials = pika.PlainCredentials("user", "password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host="localhost", # można próbować na pmazurek.ddns.net
        port=5672,
        virtual_host="/",
        credentials=credentials,
    )
)
channel = connection.channel()

channel.queue_declare(queue="Test", durable=True)
channel.basic_qos(prefetch_count=1)

channel.basic_consume(queue="Test", on_message_callback=callback)
print("[*] Nasłuchuję na wiadomości. Naciśnij CTRL+C, aby zakończyć.")

try:
    channel.start_consuming()
except KeyboardInterrupt:
    print("\n[*] Zatrzymywanie Consumera...")
    channel.stop_consuming()
    connection.close()
```

## Publisher/Subscriber

Poprzednie przykłady wykorzystywały pojedynczą kolejkę (oraz domyślny Exchange: `exchange=""`), do której można podłączyć kilku Consumerów, ale każdą wiadomość odbierał tylko jeden z nich.

Aby wielu Consumerów mogło odebrać tę samą wiadomość, należy jawnie zdefiniować `Exchange` typu `fanout`. Każdy odbiorca tworzy własną, tymczasową kolejkę i podpina ją pod ten sam Exchange.

### Publisher

Poniższy kod przedstawia Publishera, który wysyła wiadomość do Exchange typu `fanout`. Przykład nie wykorzystuje konkretnego klucza routingu i przekazuje wiadomość do każdego podpiętego odbiorcy.

```python
import pika

credentials = pika.PlainCredentials("user", "password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host="localhost", # można próbować na pmazurek.ddns.net
        port=5672,
        virtual_host="/",
        credentials=credentials,
    )
)

channel = connection.channel()
channel.exchange_declare(exchange="ex_test", exchange_type="fanout")

message = "Nowa promocja dla wszystkich użytkowników!"

channel.basic_publish(
    exchange="ex_test",
    routing_key="",  # przy fanout klucz jest ignorowany
    body=message.encode("utf-8"),
)

print(f"[x] Wysłano do wszystkich: {message}")
connection.close()
```

### Subscriber

Poniższy przykład pokazuje, jak podłączyć Subscribera, aby otrzymywał kopię każdej wiadomości wysłanej do Exchange.

```python
import pika

credentials = pika.PlainCredentials("user", "password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host="localhost", # można próbować na pmazurek.ddns.net
        port=5672,
        virtual_host="/",
        credentials=credentials,
    )
)

channel = connection.channel()
channel.exchange_declare(exchange="ex_test", exchange_type="fanout")

# queue='' -> RabbitMQ wygeneruje unikalną nazwę kolejki dla tego Subscribera
# exclusive=True -> kolejka zostanie usunięta po zamknięciu połączenia
result = channel.queue_declare(queue="", exclusive=True)
queue_name = result.method.queue

# Podpięcie własnej kolejki pod Exchange
channel.queue_bind(exchange="ex_test", queue=queue_name)


def callback(ch, method, properties, body):
    print(f"[x] Odebrano: {body.decode('utf-8')}")


channel.basic_consume(
    queue=queue_name, on_message_callback=callback, auto_ack=True
)

print(f"[*] Nasłuchuję na kolejce {queue_name}. Naciśnij CTRL+C, aby zakończyć.")

try:
    channel.start_consuming()
except KeyboardInterrupt:
    print("\n[*] Zatrzymywanie Subscribera...")
    channel.stop_consuming()
    connection.close()
```

## Zadania

1. Zmodyfikuj powyższe rozwiązania tak, aby przekazywać wiadomości w formacie JSON. Do każdej wiadomości dodaj czas jej wysłania.

## Literatura

{% embed url="https://www.rabbitmq.com/tutorials/tutorial-one-python" %}
{% embed url="https://www.rabbitmq.com/tutorials/tutorial-three-python" %}
{% embed url="https://medium.com/@sujakhu.umesh/rabbitmq-with-python-from-basics-to-advanced-messaging-patterns-a-practical-guide-18f8b43b94f8" %}