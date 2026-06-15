import paho.mqtt.client as mqtt
import json
import time
import random
import ssl
from datetime import datetime

ENDPOINT = "a3m8q28fbz9bjq-ats.iot.us-east-1.amazonaws.com"
PORT      = 8883
CLIENT_ID = "otopark-sensor-001"
TOPIC     = "otopark/doluluk"

CA_CERT   = "certs/AmazonRootCA1.pem"
CERT_FILE = "certs/certificate.pem.crt"
KEY_FILE  = "certs/private.pem.key"

OTOPARK_ID        = "OTP-ISTANBUL-001"
TOPLAM_PARK_YERI  = 10
GUNCELLEME_SURESI = 5

park_durumlari = {f"P{i+1:02d}": False for i in range(TOPLAM_PARK_YERI)}


def baglanti_kuruldu(client, userdata, flags, rc):
    if rc == 0:
        print("[✓] AWS IoT Core'a bağlandı!")
    else:
        print(f"[✗] Bağlantı başarısız. Hata kodu: {rc}")


def baglanti_kesildi(client, userdata, rc):
    if rc != 0:
        print(f"[!] Bağlantı kesildi (kod: {rc}). Yeniden bağlanılıyor...")


def mesaj_yayinla(client):
    dolu_sayisi   = sum(1 for dolu in park_durumlari.values() if dolu)
    bos_sayisi    = TOPLAM_PARK_YERI - dolu_sayisi
    doluluk_orani = round((dolu_sayisi / TOPLAM_PARK_YERI) * 100, 1)

    mesaj = {
        "otopark_id":      OTOPARK_ID,
        "timestamp":       datetime.utcnow().isoformat() + "Z",
        "park_yerleri":    park_durumlari,
        "dolu_sayi":       dolu_sayisi,
        "bos_sayi":        bos_sayisi,
        "toplam_kapasite": TOPLAM_PARK_YERI,
        "doluluk_orani":   doluluk_orani
    }

    client.publish(TOPIC, json.dumps(mesaj), qos=1)
    print(f"[→] Dolu: {dolu_sayisi}/{TOPLAM_PARK_YERI} (%{doluluk_orani}) | {mesaj['timestamp'][11:19]} UTC")


def sensor_simule_et():
    # HC-SR04 sensör davranışı: mesafe < 20cm ise araç var
    # Simülasyonda her döngüde %15 ihtimalle spot durumu değişir
    degisen_var = False
    for park_id in list(park_durumlari.keys()):
        if random.random() < 0.15:
            eski_durum = park_durumlari[park_id]
            park_durumlari[park_id] = not eski_durum
            yeni = "DOLU 🔴" if park_durumlari[park_id] else "BOŞ  🟢"
            eski = "BOŞ" if not eski_durum else "DOLU"
            print(f"    [{park_id}] {eski} → {yeni}")
            degisen_var = True

    if not degisen_var:
        print("    [=] Değişim yok")


def main():
    print(f"Otopark: {OTOPARK_ID} | Kapasite: {TOPLAM_PARK_YERI} | Endpoint: {ENDPOINT}\n")

    client = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv311, clean_session=True)
    client.on_connect    = baglanti_kuruldu
    client.on_disconnect = baglanti_kesildi

    client.tls_set(ca_certs=CA_CERT, certfile=CERT_FILE, keyfile=KEY_FILE,
                   tls_version=ssl.PROTOCOL_TLSv1_2)

    client.connect(ENDPOINT, PORT, keepalive=60)
    client.loop_start()
    time.sleep(2)

    print("[►] Simülasyon başladı. CTRL+C ile durdur.\n")

    try:
        while True:
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Sensörler okunuyor...")
            sensor_simule_et()
            mesaj_yayinla(client)
            time.sleep(GUNCELLEME_SURESI)

    except KeyboardInterrupt:
        print("\n[■] Durduruluyor...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()