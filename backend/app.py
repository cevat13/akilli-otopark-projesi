"""
============================================================
  AKILLI OTOPARK SİSTEMİ - BACKEND API (Flask)
  DynamoDB'den veri okur → Frontend'e JSON sunar
============================================================
  Kurulum: pip install -r requirements.txt
  Çalıştırma: python app.py
  API Belgeleri:
    GET /            → Dashboard (web arayüzü)
    GET /api/durum   → Güncel otopark durumu
    GET /api/gecmis  → Son 20 kayıt
    GET /api/saglik  → API sağlık kontrolü
"""

import json
import os
import boto3

from flask import Flask, jsonify, send_from_directory
from boto3.dynamodb.conditions import Key
from decimal import Decimal
from dotenv import load_dotenv

# .env dosyasını yükle (gizli bilgiler burada)
load_dotenv()

# ============================================================
# UYGULAMA BAŞLATMA
# ============================================================
app = Flask(__name__, static_folder='../frontend', template_folder='../frontend')

# AWS ve DynamoDB ayarları (.env dosyasından okunur)
AWS_REGION  = os.environ.get('AWS_REGION', 'us-east-1')
TABLE_NAME  = os.environ.get('DYNAMODB_TABLE', 'OtoparkVerileri')
OTOPARK_ID  = os.environ.get('OTOPARK_ID', 'OTP-ISTANBUL-001')

# DynamoDB istemcisi oluştur
dynamodb = boto3.resource(
    'dynamodb',
    region_name=AWS_REGION,
    aws_access_key_id=os.environ.get('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.environ.get('AWS_SECRET_ACCESS_KEY')
)


# ============================================================
# YARDIMCI: DynamoDB Decimal → Python float/int dönüşümü
# ============================================================
class DecimalEncoder(json.JSONEncoder):
    """DynamoDB'den gelen Decimal tiplerini JSON'a çeviren yardımcı sınıf"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            # Tam sayıysa int, değilse float döndür
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)

app.json_encoder = DecimalEncoder


# ============================================================
# ROTALAR (URL ENDPOINT'LERİ)
# ============================================================

@app.route('/')
def anasayfa():
    """
    Web dashboard sayfasını sunar.
    Tarayıcıdan http://localhost:5000 açıldığında burası çalışır.
    """
    return send_from_directory('../frontend', 'index.html')


@app.route('/api/durum')
def guncel_durum():
    """
    En son otopark durumunu döner.
    Frontend bu endpoint'i her 5 saniyede bir sorgular.

    Başarılı yanıt örneği:
    {
        "basarili": true,
        "otopark_id": "OTP-ISTANBUL-001",
        "timestamp": "2024-01-15T10:30:00Z",
        "park_yerleri": {"P01": false, "P02": true, ...},
        "dolu_sayi": 4,
        "bos_sayi": 6,
        "toplam": 10,
        "doluluk_orani": 40.0
    }
    """
    try:
        table = dynamodb.Table(TABLE_NAME)

        # Partition key ile sorgula, en yeni kayıt önce (ScanIndexForward=False)
        yanit = table.query(
            KeyConditionExpression=Key('otopark_id').eq(OTOPARK_ID),
            ScanIndexForward=False,  # Azalan timestamp sırası
            Limit=1                  # Sadece en son kayıt
        )

        if not yanit.get('Items'):
            return jsonify({
                'basarili': False,
                'mesaj': 'Henüz veri yok. Sensör simülatörünü başlatın.'
            }), 404

        item = yanit['Items'][0]

        return jsonify({
            'basarili':      True,
            'otopark_id':    item['otopark_id'],
            'timestamp':     item['timestamp'],
            'park_yerleri':  dict(item.get('park_yerleri', {})),
            'dolu_sayi':     int(item.get('dolu_sayi', 0)),
            'bos_sayi':      int(item.get('bos_sayi', 0)),
            'toplam':        int(item.get('toplam_kapasite', 10)),
            'doluluk_orani': float(item.get('doluluk_orani', 0))
        })

    except Exception as hata:
        print(f"[✗] /api/durum hatası: {str(hata)}")
        return jsonify({'basarili': False, 'hata': str(hata)}), 500


@app.route('/api/gecmis')
def gecmis_veriler():
    """
    Son 20 kaydı döner. Grafik çizmek için kullanılır.
    Veriler zaman sırasına göre (en eski → en yeni) döner.

    Yanıt:
    {
        "basarili": true,
        "veriler": [
            {"timestamp": "...", "dolu_sayi": 3, "doluluk_orani": 30.0},
            ...
        ]
    }
    """
    try:
        table = dynamodb.Table(TABLE_NAME)

        yanit = table.query(
            KeyConditionExpression=Key('otopark_id').eq(OTOPARK_ID),
            ScanIndexForward=False,
            Limit=20
        )

        # Sadece grafik için gereken alanları çek
        veriler = []
        for item in yanit.get('Items', []):
            veriler.append({
                'timestamp':     item['timestamp'],
                'dolu_sayi':     int(item.get('dolu_sayi', 0)),
                'bos_sayi':      int(item.get('bos_sayi', 0)),
                'doluluk_orani': float(item.get('doluluk_orani', 0))
            })

        # En eski → En yeni sırasına çevir (grafikte soldan sağa doğru)
        veriler.reverse()

        return jsonify({'basarili': True, 'veriler': veriler, 'sayi': len(veriler)})

    except Exception as hata:
        print(f"[✗] /api/gecmis hatası: {str(hata)}")
        return jsonify({'basarili': False, 'hata': str(hata)}), 500


@app.route('/api/saglik')
def saglik_kontrolu():
    """
    API'nin çalışıp çalışmadığını kontrol eder.
    AWS üzerinde monitoring için kullanılabilir.
    """
    return jsonify({
        'durum':    'çalışıyor',
        'otopark':  OTOPARK_ID,
        'tablo':    TABLE_NAME,
        'bolge':    AWS_REGION
    })


# ============================================================
# ANA BAŞLATMA
# ============================================================
if __name__ == '__main__':
    print("\n" + "=" * 55)
    print("   OTOPARK YÖNETİM SİSTEMİ - BACKEND API")
    print("=" * 55)
    print(f"  DynamoDB Tablosu : {TABLE_NAME}")
    print(f"  AWS Bölgesi      : {AWS_REGION}")
    print(f"  Otopark ID       : {OTOPARK_ID}")
    print("=" * 55)
    print("\n  Dashboard : http://localhost:5000")
    print("  API       : http://localhost:5000/api/durum")
    print("  Geçmiş    : http://localhost:5000/api/gecmis")
    print("  Sağlık    : http://localhost:5000/api/saglik\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
