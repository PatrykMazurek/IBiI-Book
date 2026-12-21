# Broker wiadomości (RabbitMQ)

Broker wiadomości (message broker), czyli serwer pośredniczący przy przekazywaniu wiadomości. Zamiast przesyłać bezpośrednio wiadomość do odbiorcy możemy przekazać do brokera (RabbitMQ) i odbiorca może odebrać wiadomość w dowolnym momencie. 

## Idea przekazywania wiadomości

Typowy przepływ wiadomości wygląda następująco:

**Producer -> Exchange -> (binding) -> Queue -> Consumer**

* Producer (producent) - aplikacja wysyła wiadomość,
* Exchange (wymiennik) - miejsce do którego producent wysyła wiadomości i podejmowana jest decyzja o przypisaniu do odpowiedniej kolejki.
* Binding - połączenie między wymiennikiem a kolejką, mechanizm opierający się o "routing key" i polega na tekstowej etykiecie wiadomości.
* Queue - kolejka z wiadomościami
* Consumer - adresat naszej wiadomości

RabbitMQ ma kilka typów exchange, z których możemy wyróżnić: direct, topic, fanout i headers.
* Direct - widomość trafia do kolejki jeżeli routing key pasuje idealnie
* Topic - pozwala na użycie wzorców np. service.*, sensor.temp.*. duże zastosowanie w  loT i systemach zarządzających.
* Fanout  - rozsyła wiadomości do wszystkich podpiętych kolejek, działa na zasadzie brodcase.
* Headers - przekazuje wiadomości na podstawie nagłówków.

## Instalacja środowiska

Jest kilka możliwości uruchomienia brokera wiadomości, można zainstalować na fizycznym urządzeniu 
{% embed url="https://tamrakar-shreyaa.medium.com/install-rabbitmq-server-on-ubuntu-50fc58837bb1" %}
{% embed url="https://www.rabbitmq.com/docs/download" %}

Inną możliwością jest zastosowanie Docker-a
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

Aby móc pracować z kolejką Rabbit MQ w języku Python wymagane jest zainstalowanie biblioteki `pika`

```bash
pip install pika
```

## Przykładowy kod

Przykładowy kod przedstawiać będzie implementacje producenta i konsumenta wiadomości

### Producent 

Poniższy skrypt przedstawia producenta, który dostarcza wiadomość do kolejki. Jeżeli w systemie nie będzie takiej kolejki, to zostanie stworzona.

```python
import pika

credential = pika.PlainCredentials("user","password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host='pmazurek.ddns.net',
        port=5672,
        virtual_host="/",
        credentials=credential))
channel = connection.channel()

channel.queue_declare(queue="Test", durable=True)

message = "testowa wiadomość"

channel.basic_publish(exchange="", routing_key="Test", body=message.encode("UTF-8"),
                     properties=pika.BasicProperties(
                         delivery_mode=pika.DeliveryMode.Persistent
                     ))

print(f"[x] wysłano {message}")
connection.close()
```

### Konsumer

Poniższy skrypt przygotowuje konsumer, który podłącza się do kolejki i oczekuje na wiadomość. Oczekiwanie na wiadomość działa w tle i z założenia wymaga potwierdzenia odebrania wiadomości.

```python
import time, pika

def callback(ch, method, properties, body):
    message = body.decode("UTF-8")
    print(f" [x] odebrano: {message}")
    time.sleep(1)
    print(f"[x] Zakończono")
    ch.basic_ack(delivery_tag=method.delivery_tag)

credential = pika.PlainCredentials("user","password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host='pmazurek.ddns.net',
        port=5672,
        virtual_host="/",
        credentials=credential))
channel = connection.channel()

channel.queue_declare(queue="Test", durable=True)
channel.basic_qos(prefetch_count=1)

channel.basic_consume(queue="Test", on_message_callback=callback)
print("[*] Nasłuchuję na wiadomości. Naciśnij CTRL+C, aby zakończyć.")
try:
    channel.start_consuming()
except:
    print("\n[*] Zatrzymywanie konsumenta...")
    channel.stop_consuming()
    connection.close()
```

## Publisher/Subscriber

Powyższe przykłady przedstawiały zastosowanie pojedyńczej kolejki, do której można było podłączyć kilku komsumerów, ale wiadomość odbierał tylko jeden konsumer. 

Rozwiązanie, w którym wielu konsumerów może odebrać tą samom wiadomość polega na zastosowaniu `Exchange`. Każdy użytkownik tworzy swoją tymczasową kolejkę i podłącza się do `exchange`.

### Publisher

Poniższy kod przedstawia `publisher-a`, który umieszcza wiadomość w Exchange. Podany przykłąd nie podaje tematu i przekazuje wiadomość do każdego użytkownika.
```python
import pika

credential = pika.PlainCredentials("user","password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host='pmazurek.ddns.net',
        port=5672,
        virtual_host="/",
        credentials=credential))

channel = connection.channel()
channel.exchange_declare(exchange='ex_test', exchange_type='fanout')

message = 'Nowa promocja dla wszystkich użytkowników!'

channel.basic_publish(
    exchange='ex_test',
    routing_key='',  # przy fanout klucz jest ignorowany
    body=message.encode('utf-8')
)

print(f" [x] Wysłano do wszystkich: {message}")
connection.close()
```

### Subscribe

Poniższy przykład przedstawia, jak można podłączyć użytkownika końcowego, aby otrzymywał takie same wiadomości jak pozostali podpięci.
```python
import pika

credential = pika.PlainCredentials("user","password")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host='pmazurek.ddns.net',
        port=5672,
        virtual_host="/",
        credentials=credential))

channel = connection.channel()
channel.exchange_declare(exchange='ex_test', exchange_type='fanout')

# queue='' -> RabbitMQ wygeneruje unikalną nazwę kolejki dla tego konsumenta
# exclusive=True -> kolejka zostanie usunięta po zamknięciu połączenia
result = channel.queue_declare(queue='', exclusive=True)
queue_name = result.method.queue

# Podpięcie własnej kolejki pod Exchange
channel.queue_bind(exchange='ex_test', queue=queue_name)

def callback(ch, method, properties, body):
    print(f" [x] Odebrano: {body.decode('utf-8')}")

channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)

print(f' [*] Nasłuchuję na kolejce {queue_name}. CTRL+C aby wyjść.')
channel.start_consuming()
```

## Zadania

1. Zmodyfikuj powyższe rozwiązania tak, aby można było przekazywać wiadomości w postaci JSON-a. Do każdej wiadomości dodaj czas, wysłania wiadomości.

## Literatura

{% embed url="https://www.rabbitmq.com/tutorials/tutorial-one-python" %}
{% embed url="https://www.rabbitmq.com/tutorials/tutorial-three-python" %}
{% embed url="https://medium.com/@sujakhu.umesh/rabbitmq-with-python-from-basics-to-advanced-messaging-patterns-a-practical-guide-18f8b43b94f8" %}