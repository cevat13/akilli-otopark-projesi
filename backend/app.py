import json
import os
import boto3

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from boto3.dynamodb.conditions import Key
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder='../frontend', template_folder='../frontend')
CORS(app)

AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
TABLE_NAME = os.environ.get('DYNAMODB_TABLE', 'OtoparkVerileri')
OTOPARK_ID = os.environ.get('OTOPARK_ID', 'OTP-ISTANBUL-001')

dynamodb = boto3.resource(
    'dynamodb',
    region_name=AWS_REGION,
    aws_access_key_id=os.environ.get('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.environ.get('AWS_SECRET_ACCESS_KEY')
)


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)

app.json_encoder = DecimalEncoder


@app.route('/')
def anasayfa():
    return send_from_directory('../frontend', 'index.html')


@app.route('/api/durum')
def guncel_durum():
    try:
        table = dynamodb.Table(TABLE_NAME)
        yanit = table.query(
            KeyConditionExpression=Key('otopark_id').eq(OTOPARK_ID),
            ScanIndexForward=False,
            Limit=1
        )

        if not yanit.get('Items'):
            return jsonify({'basarili': False, 'mesaj': 'Veri bulunamadı.'}), 404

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
        return jsonify({'basarili': False, 'hata': str(hata)}), 500


@app.route('/api/gecmis')
def gecmis_veriler():
    try:
        table = dynamodb.Table(TABLE_NAME)
        yanit = table.query(
            KeyConditionExpression=Key('otopark_id').eq(OTOPARK_ID),
            ScanIndexForward=False,
            Limit=20
        )

        veriler = []
        for item in yanit.get('Items', []):
            veriler.append({
                'timestamp':     item['timestamp'],
                'dolu_sayi':     int(item.get('dolu_sayi', 0)),
                'bos_sayi':      int(item.get('bos_sayi', 0)),
                'doluluk_orani': float(item.get('doluluk_orani', 0))
            })

        veriler.reverse()
        return jsonify({'basarili': True, 'veriler': veriler, 'sayi': len(veriler)})

    except Exception as hata:
        return jsonify({'basarili': False, 'hata': str(hata)}), 500


@app.route('/api/saglik')
def saglik_kontrolu():
    return jsonify({'durum': 'çalışıyor', 'otopark': OTOPARK_ID, 'tablo': TABLE_NAME, 'bolge': AWS_REGION})


if __name__ == '__main__':
    print(f"Backend başlatıldı | Tablo: {TABLE_NAME} | Bölge: {AWS_REGION}")
    app.run(debug=True, host='0.0.0.0', port=5000)