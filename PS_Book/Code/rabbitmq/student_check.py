import time, pika, json

def callback(ch, method, properties, body):
    # message = body.decode("UTF-8")
    json_message = json.loads(body.decode("UTF-8"))
    print(f" [x] odebrano:")
    print(f"czas: {json_message['time']}")
    print(f"czas: {json_message['indeks']}")

    time.sleep(1)
    print(f"[x] Zakończono")
    ch.basic_ack(delivery_tag=method.delivery_tag)


credential = pika.PlainCredentials("admin","zmien_to_silne_haslo")
connection = pika.BlockingConnection(
    pika.ConnectionParameters(
        host='pmazurek.ddns.net',
        port=5672,
        virtual_host="/",
        credentials=credential))
channel = connection.channel()

channel.queue_declare(queue="check_student", durable=True)
channel.basic_qos(prefetch_count=1)

channel.basic_consume(queue="check_student", on_message_callback=callback)
print("[*] Nasłuchuję na wiadomości. Naciśnij CTRL+C, aby zakończyć.")
try:
    channel.start_consuming()
except:
    print("\n[*] Zatrzymywanie konsumenta...")
    channel.stop_consuming()
    connection.close()