"""
============================================================
  AKILLI OTOPARK SİSTEMİ - SENSÖR SİMÜLATÖRÜ
  HC-SR04 Ultrasonik Sensör Simülasyonu
  MQTT Protokolü → AWS IoT Core
============================================================
  Kurulum: pip install paho-mqtt
  Çalıştırma: python sensor_simulator.py
"""

import paho.mqtt.client as mqtt
import json
import time
import random
import ssl
from datetime import datetime

# ============================================================
# BURAYI KENDİ AWS BİLGİLERİNİZLE DEĞİŞTİRİN!
# ============================================================
ENDPOINT = "YOUR_ENDPOINT.iot.us-east-1.amazonaws.com"  # IoT Core endpoint'iniz
PORT      = 8883                                          # MQTT TLS portu (değiştirmeyin)
CLIENT_ID = "otopark-sensor-001"                         # Benzersiz bir isim verin
TOPIC     = "otopark/doluluk"                            # IoT Rule ile eşleşmeli

# Sertifika dosya yolları (sensor/certs/ klasörüne koyun)
CA_CERT   = "certs/AmazonRootCA1.pem"
CERT_FILE = "certs/certificate.pem.crt"
KEY_FILE  = "certs/private.pem.key"
# ============================================================

# Otopark ayarları
OTOPARK_ID        = "OTP-ISTANBUL-001"
TOPLAM_PARK_YERI  = 10
GUNCELLEME_SURESI = 5  # saniye (5 saniyede bir veri gönderilir)

# Park yerleri başlangıç durumu: P01..P10 hepsi boş
park_durumlari = {f"P{i+1:02d}": False for i in range(TOPLAM_PARK_YERI)}


def baglanti_kuruldu(client, userdata, flags, rc):
    """MQTT bağlantısı kurulduğunda tetiklenir"""
    if rc == 0:
        print("[✓] AWS IoT Core'a bağlandı!")
    else:
        print(f"[✗] Bağlantı başarısız. Hata kodu: {rc}")
        print("    → Endpoint ve sertifikaları kontrol edin.")


def baglanti_kesildi(client, userdata, rc):
    """Bağlantı kesildiğinde tetiklenir"""
    if rc != 0:
        print(f"[!] Bağlantı beklenmedik şekilde kesildi (kod: {rc}). Yeniden bağlanılıyor...")


def mesaj_yayinla(client):
    """
    Mevcut park doluluk verilerini JSON formatında MQTT ile yayınlar.
    HC-SR04 gerçekte mesafe ölçer; belirli eşiğin altındaysa araç var demektir.
    Biz bunu rastgele True/False ile simüle ediyoruz.
    """
    dolu_sayisi    = sum(1 for dolu in park_durumlari.values() if dolu)
    bos_sayisi     = TOPLAM_PARK_YERI - dolu_sayisi
    doluluk_orani  = round((dolu_sayisi / TOPLAM_PARK_YERI) * 100, 1)

    mesaj = {
        "otopark_id":       OTOPARK_ID,
        "timestamp":        datetime.utcnow().isoformat() + "Z",  # UTC ISO 8601
        "park_yerleri":     park_durumlari,                        # Her spot durumu
        "dolu_sayi":        dolu_sayisi,
        "bos_sayi":         bos_sayisi,
        "toplam_kapasite":  TOPLAM_PARK_YERI,
        "doluluk_orani":    doluluk_orani                          # Yüzde olarak
    }

    # MQTT'ye gönder (qos=1: en az bir kez teslim garantisi)
    sonuc = client.publish(TOPIC, json.dumps(mesaj), qos=1)

    print(f"[→] Veri gönderildi | "
          f"Dolu: {dolu_sayisi}/{TOPLAM_PARK_YERI} (%{doluluk_orani}) | "
          f"Saat: {mesaj['timestamp'][11:19]} UTC")
    return sonuc


def sensor_simule_et():
    """
    HC-SR04 ultrasonik sensörlerin davranışını simüle eder.

    Gerçek sistemde:
      - Sensör ultrasonik dalga yayar, dönüş süresini ölçer
      - Mesafe = (Dönüş süresi × Ses hızı) / 2
      - Mesafe < 20 cm → Araç VAR (DOLU)
      - Mesafe > 20 cm → Araç YOK (BOŞ)

    Simülasyonda:
      - Her 5 saniyede %15 ihtimalle herhangi bir spot durumu değişir
      - Bu, gerçekçi bir otopark trafiğini temsil eder
    """
    degisen_var = False
    for park_id in list(park_durumlari.keys()):
        if random.random() < 0.15:  # %15 ihtimalle durum değişir
            eski_durum = park_durumlari[park_id]
            park_durumlari[park_id] = not eski_durum
            yeni = "DOLU 🔴" if park_durumlari[park_id] else "BOŞ  🟢"
            eski = "BOŞ " if not eski_durum else "DOLU"
            print(f"    [{park_id}] {eski} → {yeni}")
            degisen_var = True

    if not degisen_var:
        print("    [=] Bu döngüde değişim yok")


def main():
    """Ana program - sensör simülasyonunu başlatır"""
    print("\n" + "=" * 60)
    print("     AKILLI OTOPARK SİSTEMİ - SENSÖR SİMÜLATÖRÜ")
    print("=" * 60)
    print(f"  Otopark ID    : {OTOPARK_ID}")
    print(f"  Kapasite      : {TOPLAM_PARK_YERI} park yeri")
    print(f"  MQTT Konusu   : {TOPIC}")
    print(f"  Güncelleme    : Her {GUNCELLEME_SURESI} saniyede bir")
    print(f"  AWS Endpoint  : {ENDPOINT}")
    print("=" * 60 + "\n")

    # MQTT istemcisi oluştur
    client = mqtt.Client(
        client_id=CLIENT_ID,
        protocol=mqtt.MQTTv311,
        clean_session=True
    )

    # Olay fonksiyonlarını bağla
    client.on_connect    = baglanti_kuruldu
    client.on_disconnect = baglanti_kesildi

    # AWS IoT Core → TLS/SSL sertifika zorunlu
    print("[…] Sertifikalar yükleniyor...")
    try:
        client.tls_set(
            ca_certs=CA_CERT,
            certfile=CERT_FILE,
            keyfile=KEY_FILE,
            tls_version=ssl.PROTOCOL_TLSv1_2
        )
        print("[✓] Sertifikalar yüklendi.")
    except FileNotFoundError as e:
        print(f"[✗] Sertifika bulunamadı: {e}")
        print("    → certs/ klasörüne AWS sertifikalarını kopyalayın.")
        return

    # AWS IoT Core'a bağlan
    print(f"[…] {ENDPOINT}:{PORT} adresine bağlanılıyor...")
    try:
        client.connect(ENDPOINT, PORT, keepalive=60)
    except Exception as e:
        print(f"[✗] Bağlantı hatası: {e}")
        print("    → Endpoint adresini ve internet bağlantınızı kontrol edin.")
        return

    # Arka planda MQTT döngüsünü başlat
    client.loop_start()
    time.sleep(2)  # Bağlantının kurulmasını bekle

    print("\n[►] Simülasyon başladı. Durdurmak için CTRL+C basın.\n")
    print("-" * 60)

    try:
        while True:
            print(f"\n[⏱] {datetime.now().strftime('%H:%M:%S')} - Sensörler okunuyor...")
            sensor_simule_et()   # Sensör değişimlerini simüle et
            mesaj_yayinla(client) # Veriyi AWS IoT Core'a gönder
            time.sleep(GUNCELLEME_SURESI)

    except KeyboardInterrupt:
        print("\n\n[■] Durdurma isteği alındı...")

    finally:
        client.loop_stop()
        client.disconnect()
        print("[✓] Bağlantı kapatıldı. Güle güle!")


if __name__ == "__main__":
    main()
