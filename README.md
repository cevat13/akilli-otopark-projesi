# Akıllı Otopark Yönetim Sistemi
3522 Bulut Bilişim Dersi - Proje 7: IoT ve Akıllı Şehir Uygulaması

## Proje Hakkında

Bir otoparkta her park yerine yerleştirilmiş HC-SR04 ultrasonik sensörlerin davranışını simüle eden, verileri MQTT protokolü ile AWS IoT Core'a ileten ve web arayüzünde gerçek zamanlı gösteren bir sistemdir.

## Mimari

Sensör simülatörü MQTT üzerinden AWS IoT Core'a veri gönderir. IoT Core kuralı bu veriyi Lambda fonksiyonuna yönlendirir. Lambda veriyi DynamoDB'ye kaydeder. Flask backend DynamoDB'den okuyarak web dashboard'a sunar.

```
sensor_simulator.py → AWS IoT Core → Lambda → DynamoDB → Flask API → index.html
```

## Proje Yapısı

```
├── sensor/
│   ├── sensor_simulator.py
│   └── certs/
├── lambda/
│   └── lambda_function.py
├── backend/
│   ├── app.py
│   └── .env.example
└── frontend/
    └── index.html
```

## Çalıştırma

Sensör:
```
cd sensor
pip install paho-mqtt
python sensor_simulator.py
```

Backend:
```
cd backend
pip install flask boto3 python-dotenv flask-cors
python app.py
```

Dashboard: http://localhost:5000

## Teknolojiler

- Python, Flask
- MQTT (paho-mqtt)
- AWS IoT Core, Lambda, DynamoDB
- HTML5, Chart.js