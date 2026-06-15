import json
import boto3
import os
from decimal import Decimal
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('DYNAMODB_TABLE', 'OtoparkVerileri')


def lambda_handler(event, context):
    print(f"[Gelen IoT Mesajı] {json.dumps(event, ensure_ascii=False)}")

    try:
        table = dynamodb.Table(TABLE_NAME)

        otopark_id      = event.get('otopark_id', 'BILINMIYOR')
        timestamp       = event.get('timestamp', datetime.utcnow().isoformat() + "Z")
        park_yerleri    = event.get('park_yerleri', {})
        dolu_sayi       = int(event.get('dolu_sayi', 0))
        bos_sayi        = int(event.get('bos_sayi', 0))
        toplam_kapasite = int(event.get('toplam_kapasite', dolu_sayi + bos_sayi))
        doluluk_orani   = Decimal(str(event.get('doluluk_orani', 0.0)))

        park_yerleri_temiz = {str(k): bool(v) for k, v in park_yerleri.items()}

        # TTL: 24 saat sonra otomatik silinsin
        ttl_zamani = int(datetime.utcnow().timestamp()) + (24 * 60 * 60)

        item = {
            'otopark_id':      otopark_id,
            'timestamp':       timestamp,
            'park_yerleri':    park_yerleri_temiz,
            'dolu_sayi':       dolu_sayi,
            'bos_sayi':        bos_sayi,
            'toplam_kapasite': toplam_kapasite,
            'doluluk_orani':   doluluk_orani,
            'ttl':             ttl_zamani
        }

        table.put_item(Item=item)
        print(f"[✓] Kaydedildi → {otopark_id} | {dolu_sayi}/{toplam_kapasite} dolu")

        return {
            'statusCode': 200,
            'body': json.dumps({
                'mesaj': 'Başarıyla kaydedildi',
                'otopark_id': otopark_id,
                'timestamp': timestamp,
                'dolu_sayi': dolu_sayi
            }, ensure_ascii=False)
        }

    except KeyError as hata:
        print(f"[✗] Eksik alan: {str(hata)}")
        return {
            'statusCode': 400,
            'body': json.dumps({'hata': str(hata)}, ensure_ascii=False)
        }

    except Exception as hata:
        print(f"[✗] Hata: {str(hata)}")
        raise hata