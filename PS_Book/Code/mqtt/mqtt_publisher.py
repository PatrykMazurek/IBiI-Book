import time
import paho.mqtt.client as mqtt

BROKER = "192.168.0.102"
PORT = 1883
TOPIC = "mordeczka/test/"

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