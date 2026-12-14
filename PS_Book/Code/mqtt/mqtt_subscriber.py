import paho.mqtt.client as mqtt

BROKER = "192.168.0.102" # pi-server
PORT = 1883
TOPIC = "mordeczka/test/"

def on_connect(client, userdata, flag, reason_code, properties):
    if reason_code == 0:
        print("połączono z brokerem")
        client.subscribe(TOPIC)
        print(f"nasłuchuje na temacie {TOPIC}")
    else:
        print(f"błąd połączenia kod: {reason_code}")

def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8")
    print(f"Odebrano {msg.topic}: {payload}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(BROKER, PORT, keepalive=60)

client.loop_forever()