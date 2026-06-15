# 🅿 Akıllı Otopark Yönetim Sistemi
### 3522 Bulut Bilişim Dersi — Proje 7: IoT ve Akıllı Şehir Uygulaması

---

## 📌 Proje Özeti

Bu proje, bir otoparkta park yerlerinin doluluk durumunu **gerçek zamanlı** olarak izleyen
IoT tabanlı bir bulut uygulamasıdır.

- **HC-SR04** ultrasonik sensör davranışı simüle edilir
- Veriler **MQTT protokolü** ile **AWS IoT Core**'a iletilir
- **AWS Lambda** fonksiyonu verileri **DynamoDB**'ye yazar
- **Flask (Python)** backend API'yi sunar
- **Web Dashboard** gerçek zamanlı doluluk durumunu gösterir

---

## 🏗 Mimari

```
[Sensör Simülatörü]
   sensor_simulator.py
         │
         │ MQTT (TLS, port 8883)
         ▼
[AWS IoT Core]
   MQTT Broker
         │
         │ IoT Rule (SQL: SELECT * FROM 'otopark/doluluk')
         ▼
[AWS Lambda]
   lambda_function.py
         │
         │ boto3 (AWS SDK)
         ▼
[AWS DynamoDB]
   OtoparkVerileri tablosu
         │
         │ boto3 (AWS SDK)
         ▼
[Flask Backend]           [Web Dashboard]
   backend/app.py   ◄──   frontend/index.html
   GET /api/durum          (Polling: 5 sn)
   GET /api/gecmis
```

---

## 📁 Proje Yapısı

```
smart-parking/
├── sensor/
│   ├── sensor_simulator.py   # HC-SR04 sensör simülatörü
│   ├── requirements.txt      # paho-mqtt
│   └── certs/                # AWS IoT sertifikaları (GIT'e YÜKLEME!)
│       ├── AmazonRootCA1.pem
│       ├── certificate.pem.crt
│       └── private.pem.key
├── lambda/
│   └── lambda_function.py    # AWS Lambda fonksiyonu
├── backend/
│   ├── app.py                # Flask REST API
│   ├── requirements.txt      # flask, boto3, python-dotenv
│   └── .env.example          # Çevre değişkenleri şablonu
├── frontend/
│   └── index.html            # Web dashboard
└── README.md
```

---

## ⚙️ Kurulum ve Çalıştırma

### 1. Sensör Simülatörü

```bash
cd sensor
pip install -r requirements.txt

# sensor_simulator.py içinde ENDPOINT'i doldurun
# certs/ klasörüne AWS sertifikalarını kopyalayın

python sensor_simulator.py
```

### 2. Backend API

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# .env dosyasını AWS bilgilerinizle doldurun

python app.py
```

### 3. Dashboard

Tarayıcıda açın: `http://localhost:5000`

---

## 🔧 Kullanılan Teknolojiler

| Katman | Teknoloji |
|--------|-----------|
| Dil | Python 3.x |
| IoT Protokol | MQTT (paho-mqtt) |
| Bulut | AWS IoT Core, Lambda, DynamoDB |
| Backend | Flask |
| Frontend | HTML5, CSS3, Chart.js |
| Sensör | HC-SR04 (simüle) |

---

## 📊 API Endpoint'leri

| Endpoint | Açıklama |
|----------|----------|
| `GET /` | Web dashboard |
| `GET /api/durum` | Güncel park durumu |
| `GET /api/gecmis` | Son 20 kayıt |
| `GET /api/saglik` | API sağlık kontrolü |

---

## ⚠️ Güvenlik Notu

`certs/` klasörü ve `.env` dosyası **GİT'E YÜKLENMEMELİDİR**.
`.gitignore` dosyasına eklenmiştir.

---

## 👤 Proje Bilgisi

- **Ders**: 3522 Bulut Bilişim
- **Proje**: 7 - IoT ve Akıllı Şehir Uygulaması
- **Konu**: Akıllı Otopark Doluluk Sensörü
