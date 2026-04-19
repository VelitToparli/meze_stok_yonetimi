import pandas as pd
import numpy as np
from datetime import datetime, timedelta

class MezeVeriOlusturucu:
    """İzmir meze dükkanı için gerçekçi sentetik satış verisi oluşturur."""
    
    def __init__(self):
        # Meze ürünleri ve özellikleri
        self.urunler = {
            'Acılı Ezme': {'baz_satis': 45, 'raf_omru': 5, 'birim': 'kg', 'kategori': 'ezme'},
            'Atom': {'baz_satis': 35, 'raf_omru': 5, 'birim': 'kg', 'kategori': 'ezme'},
            'Haydari': {'baz_satis': 50, 'raf_omru': 4, 'birim': 'kg', 'kategori': 'yogurtlu'},
            'Patlıcan Salatası': {'baz_satis': 55, 'raf_omru': 3, 'birim': 'kg', 'kategori': 'salata'},
            'Humus': {'baz_satis': 40, 'raf_omru': 5, 'birim': 'kg', 'kategori': 'ezme'},
            'Fava': {'baz_satis': 30, 'raf_omru': 4, 'birim': 'kg', 'kategori': 'baklagil'},
            'Şakşuka': {'baz_satis': 48, 'raf_omru': 3, 'birim': 'kg', 'kategori': 'sebzeli'},
            'Közlenmiş Biber': {'baz_satis': 42, 'raf_omru': 4, 'birim': 'kg', 'kategori': 'sebzeli'},
            'Yaprak Sarma': {'baz_satis': 60, 'raf_omru': 5, 'birim': 'porsiyon', 'kategori': 'sarma'},
            'Zeytinyağlı Enginar': {'baz_satis': 25, 'raf_omru': 3, 'birim': 'porsiyon', 'kategori': 'zeytinyagli'},
            'Barbunya Pilaki': {'baz_satis': 35, 'raf_omru': 4, 'birim': 'kg', 'kategori': 'baklagil'},
            'Cacık': {'baz_satis': 55, 'raf_omru': 2, 'birim': 'kg', 'kategori': 'yogurtlu'},
            'Muhammara': {'baz_satis': 28, 'raf_omru': 6, 'birim': 'kg', 'kategori': 'ezme'},
            'Kısır': {'baz_satis': 38, 'raf_omru': 3, 'birim': 'kg', 'kategori': 'salata'},
            'Piyaz': {'baz_satis': 45, 'raf_omru': 2, 'birim': 'kg', 'kategori': 'salata'},
        }
        
        # Mevsimsel katsayılar (İzmir iklimi)
        self.mevsim_katsayilari = {
            'ezme': [0.7, 0.75, 0.85, 0.95, 1.1, 1.3, 1.4, 1.35, 1.15, 0.9, 0.8, 0.7],
            'yogurtlu': [0.6, 0.65, 0.8, 0.95, 1.2, 1.5, 1.6, 1.55, 1.2, 0.85, 0.7, 0.6],
            'salata': [0.7, 0.75, 0.9, 1.05, 1.2, 1.35, 1.4, 1.35, 1.15, 0.95, 0.8, 0.7],
            'sebzeli': [0.8, 0.85, 0.95, 1.1, 1.2, 1.25, 1.3, 1.25, 1.1, 0.95, 0.85, 0.8],
            'baklagil': [1.2, 1.15, 1.05, 0.95, 0.85, 0.75, 0.7, 0.75, 0.9, 1.0, 1.1, 1.2],
            'sarma': [0.9, 0.95, 1.0, 1.1, 1.15, 1.2, 1.25, 1.2, 1.1, 1.0, 0.95, 0.9],
            'zeytinyagli': [0.8, 0.85, 1.0, 1.15, 1.2, 1.1, 1.05, 1.1, 1.15, 1.05, 0.9, 0.8],
        }
        
        # Hafta içi/sonu katsayıları
        self.hafta_katsayisi = {
            0: 0.85,  # Pazartesi
            1: 0.9,   # Salı
            2: 0.95,  # Çarşamba
            3: 1.0,   # Perşembe
            4: 1.15,  # Cuma
            5: 1.3,   # Cumartesi
            6: 1.2,   # Pazar
        }
    
    def veri_olustur(self, baslangic_tarihi: str, bitis_tarihi: str) -> pd.DataFrame:
        """Belirtilen tarih aralığı için satış verisi oluşturur."""
        
        np.random.seed(42)
        tarihler = pd.date_range(start=baslangic_tarihi, end=bitis_tarihi, freq='D')
        
        veriler = []
        
        for tarih in tarihler:
            ay = tarih.month
            gun = tarih.dayofweek
            
            for urun, ozellik in self.urunler.items():
                kategori = ozellik['kategori']
                baz = ozellik['baz_satis']
                
                # Mevsimsel etki
                mevsim_etki = self.mevsim_katsayilari[kategori][ay - 1]
                
                # Hafta günü etkisi
                gun_etki = self.hafta_katsayisi[gun]
                
                # Rastgele varyasyon
                rastgele = np.random.normal(1, 0.15)
                
                # Özel günler (bayramlar, yılbaşı vb.)
                ozel_gun_etki = 1.0
                if (ay == 1 and tarih.day == 1):  # Yılbaşı
                    ozel_gun_etki = 1.5
                elif (ay == 4 and tarih.day >= 23):  # Ramazan tahmini
                    ozel_gun_etki = 1.4
                
                # Toplam satış hesaplama
                satis = max(0, int(baz * mevsim_etki * gun_etki * rastgele * ozel_gun_etki))
                
                veriler.append({
                    'tarih': tarih,
                    'urun_adi': urun,
                    'kategori': kategori,
                    'satis_miktari': satis,
                    'birim': ozellik['birim'],
                    'raf_omru_gun': ozellik['raf_omru'],
                    'ay': ay,
                    'gun': gun,
                    'hafta': tarih.isocalendar()[1],
                    'yil': tarih.year
                })
        
        return pd.DataFrame(veriler)
    
    def veriyi_kaydet(self, df: pd.DataFrame, dosya_yolu: str):
        """Veriyi CSV dosyasına kaydeder."""
        df.to_csv(dosya_yolu, index=False, encoding='utf-8-sig')
        print(f"Veri başarıyla kaydedildi: {dosya_yolu}")
