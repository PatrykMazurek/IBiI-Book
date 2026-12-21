import pika


credential = pika.PlainCredentials("admin","zmien_to_silne_haslo")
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