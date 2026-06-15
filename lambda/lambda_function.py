"""
============================================================
  AKILLI OTOPARK SİSTEMİ - AWS LAMBDA FONKSİYONU
  AWS IoT Core → Lambda → DynamoDB
============================================================
  Bu dosyayı Lambda'ya ZIP olarak yükleyeceksiniz.
  Çevre değişkeni: DYNAMODB_TABLE = OtoparkVerileri
"""

import json
import boto3
import os
from decimal import Decimal
from datetime import datetime


# DynamoDB bağlantısı (Lambda'da IAM rolü ile otomatik auth)
dynamodb  = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('DYNAMODB_TABLE', 'OtoparkVerileri')


def lambda_handler(event, context):
    """
    AWS IoT Core'dan gelen MQTT mesajını işler ve DynamoDB'ye kaydeder.

    Parametreler:
        event   : IoT Core'un gönderdiği JSON veri (sensor_simulator.py'nin yazdığı)
        context : Lambda çalışma zamanı bilgisi (log, timeout vs.)

    Dönüş:
        200 OK ve kayıt bilgisi ya da hata mesajı
    """

    # Gelen veriyi logla (CloudWatch'ta görebilirsiniz)
    print(f"[Gelen IoT Mesajı] {json.dumps(event, ensure_ascii=False)}")

    try:
        table = dynamodb.Table(TABLE_NAME)

        # Gelen JSON'dan verileri çıkar (varsayılan değerlerle güvenli)
        otopark_id       = event.get('otopark_id', 'BILINMIYOR')
        timestamp        = event.get('timestamp', datetime.utcnow().isoformat() + "Z")
        park_yerleri     = event.get('park_yerleri', {})
        dolu_sayi        = int(event.get('dolu_sayi', 0))
        bos_sayi         = int(event.get('bos_sayi', 0))
        toplam_kapasite  = int(event.get('toplam_kapasite', dolu_sayi + bos_sayi))

        # Doluluk oranı: DynamoDB Decimal istiyor (float değil)
        doluluk_orani = Decimal(str(event.get('doluluk_orani', 0.0)))

        # Park yerlerini düzenle (boolean değerleri garantile)
        park_yerleri_temiz = {
            str(k): bool(v)
            for k, v in park_yerleri.items()
        }

        # TTL (Time To Live): 24 saat sonra otomatik silinsin
        # DynamoDB TTL özelliği için epoch saniye cinsinden
        ttl_zamani = int(datetime.utcnow().timestamp()) + (24 * 60 * 60)

        # DynamoDB öğesi oluştur
        item = {
            'otopark_id':      otopark_id,         # Partition Key (bölümleme anahtarı)
            'timestamp':       timestamp,            # Sort Key (sıralama anahtarı)
            'park_yerleri':    park_yerleri_temiz,
            'dolu_sayi':       dolu_sayi,
            'bos_sayi':        bos_sayi,
            'toplam_kapasite': toplam_kapasite,
            'doluluk_orani':   doluluk_orani,
            'ttl':             ttl_zamani            # Otomatik silme zamanı
        }

        # DynamoDB'ye yaz
        table.put_item(Item=item)

        print(f"[✓] Kaydedildi → {otopark_id} | "
              f"{dolu_sayi}/{toplam_kapasite} dolu | "
              f"Zaman: {timestamp}")

        return {
            'statusCode': 200,
            'body': json.dumps({
                'mesaj':      'Başarıyla kaydedildi',
                'otopark_id': otopark_id,
                'timestamp':  timestamp,
                'dolu_sayi':  dolu_sayi
            }, ensure_ascii=False)
        }

    except KeyError as hata:
        # Eksik alan hatası
        mesaj = f"Eksik alan: {str(hata)}"
        print(f"[✗] {mesaj}")
        return {
            'statusCode': 400,
            'body': json.dumps({'hata': mesaj}, ensure_ascii=False)
        }

    except Exception as hata:
        # Beklenmedik hata - CloudWatch'ta görünür
        print(f"[✗] Kritik hata: {str(hata)}")
        raise hata  # Lambda'nın otomatik yeniden deneme mekanizması için
