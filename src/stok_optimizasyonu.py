import pandas as pd
import numpy as np
from typing import Dict, List, Tuple

class StokOptimizasyonu:
    """Meze dükkanı için stok optimizasyonu ve sipariş önerisi."""
    
    def __init__(self):
        # Güvenlik stoku çarpanı (talep belirsizliği için)
        self.guvenlik_carpani = 1.2
        
        # Minimum sipariş miktarları (kg veya porsiyon)
        self.min_siparis = {
            'ezme': 5,
            'yogurtlu': 5,
            'salata': 5,
            'sebzeli': 5,
            'baklagil': 5,
            'sarma': 20,
            'zeytinyagli': 10,
        }
    
    def siparis_sikligi_hesapla(self, raf_omru: int) -> Tuple[int, str]:
        """Raf ömrüne göre optimal sipariş sıklığını hesaplar."""
        
        # Güvenlik payı ile sipariş sıklığı (raf ömrünün %70'i)
        siklik = max(1, int(raf_omru * 0.7))
        
        if siklik == 1:
            aciklama = "Günlük"
        elif siklik == 2:
            aciklama = "2 günde bir"
        elif siklik == 3:
            aciklama = "3 günde bir"
        elif siklik <= 5:
            aciklama = f"Haftada 2 kez ({siklik} günde bir)"
        else:
            aciklama = "Haftalık"
        
        return siklik, aciklama
    
    def siparis_miktari_hesapla(
        self, 
        gunluk_tahmin: float, 
        siparis_sikligi: int, 
        kategori: str
    ) -> float:
        """Optimal sipariş miktarını hesaplar."""
        
        # Sipariş dönemindeki tahmini satış
        donem_satis = gunluk_tahmin * siparis_sikligi
        
        # Güvenlik stoku ekle
        guvenli_miktar = donem_satis * self.guvenlik_carpani
        
        # Minimum sipariş kontrolü
        min_miktar = self.min_siparis.get(kategori, 5)
        
        return max(min_miktar, round(guvenli_miktar, 1))
    
    def aylik_siparis_plani(
        self, 
        tahminler_df: pd.DataFrame,
        hedef_ay: int,
        hedef_yil: int
    ) -> pd.DataFrame:
        """Aylık sipariş planı oluşturur."""
        
        # Ayın gün sayısı
        if hedef_ay == 12:
            sonraki_ay = 1
            sonraki_yil = hedef_yil + 1
        else:
            sonraki_ay = hedef_ay + 1
            sonraki_yil = hedef_yil
        
        baslangic = pd.Timestamp(year=hedef_yil, month=hedef_ay, day=1)
        bitis = pd.Timestamp(year=sonraki_yil, month=sonraki_ay, day=1) - pd.Timedelta(days=1)
        gun_sayisi = (bitis - baslangic).days + 1
        
        plan = []
        
        for _, row in tahminler_df.iterrows():
            urun = row['urun_adi']
            aylik_satis = row['tahmini_aylik_satis']
            raf_omru = row['raf_omru_gun']
            kategori = row['kategori']
            birim = row['birim']
            
            # Günlük ortalama satış
            gunluk_ort = aylik_satis / gun_sayisi
            
            # Sipariş sıklığı
            siparis_sikligi, siklik_aciklama = self.siparis_sikligi_hesapla(raf_omru)
            
            # Sipariş miktarı
            siparis_miktari = self.siparis_miktari_hesapla(
                gunluk_ort, siparis_sikligi, kategori
            )
            
            # Aydaki toplam sipariş sayısı
            siparis_sayisi = int(np.ceil(gun_sayisi / siparis_sikligi))
            
            # Toplam sipariş miktarı
            toplam_siparis = siparis_miktari * siparis_sayisi
            
            # Fire tahmini (fazla siparişin %10'u)
            fire_tahmini = max(0, (toplam_siparis - aylik_satis) * 0.1)
            
            plan.append({
                'urun_adi': urun,
                'kategori': kategori,
                'raf_omru_gun': raf_omru,
                'tahmini_aylik_satis': aylik_satis,
                'gunluk_ortalama': round(gunluk_ort, 1),
                'siparis_sikligi_gun': siparis_sikligi,
                'siparis_sikligi_aciklama': siklik_aciklama,
                'siparis_miktari': siparis_miktari,
                'birim': birim,
                'aylik_siparis_sayisi': siparis_sayisi,
                'toplam_siparis_miktari': round(toplam_siparis, 1),
                'tahmini_fire': round(fire_tahmini, 1),
            })
        
        return pd.DataFrame(plan).sort_values('tahmini_aylik_satis', ascending=False)
    
    def haftalik_siparis_takvimi(
        self,
        siparis_plani: pd.DataFrame,
        hedef_ay: int,
        hedef_yil: int
    ) -> pd.DataFrame:
        """Haftalık sipariş takvimi oluşturur."""
        
        if hedef_ay == 12:
            sonraki_ay = 1
            sonraki_yil = hedef_yil + 1
        else:
            sonraki_ay = hedef_ay + 1
            sonraki_yil = hedef_yil
        
        baslangic = pd.Timestamp(year=hedef_yil, month=hedef_ay, day=1)
        bitis = pd.Timestamp(year=sonraki_yil, month=sonraki_ay, day=1) - pd.Timedelta(days=1)
        
        takvim = []
        
        for _, row in siparis_plani.iterrows():
            urun = row['urun_adi']
            siklik = row['siparis_sikligi_gun']
            miktar = row['siparis_miktari']
            birim = row['birim']
            
            siparis_tarih = baslangic
            while siparis_tarih <= bitis:
                takvim.append({
                    'tarih': siparis_tarih,
                    'gun_adi': siparis_tarih.strftime('%A'),
                    'hafta': siparis_tarih.isocalendar()[1],
                    'urun_adi': urun,
                    'siparis_miktari': miktar,
                    'birim': birim
                })
                siparis_tarih += pd.Timedelta(days=siklik)
        
        df_takvim = pd.DataFrame(takvim)
        df_takvim['gun_adi'] = df_takvim['gun_adi'].map({
            'Monday': 'Pazartesi',
            'Tuesday': 'Salı',
            'Wednesday': 'Çarşamba',
            'Thursday': 'Perşembe',
            'Friday': 'Cuma',
            'Saturday': 'Cumartesi',
            'Sunday': 'Pazar'
        })
        
        return df_takvim.sort_values(['tarih', 'urun_adi'])
    
    def kritik_urunler(self, siparis_plani: pd.DataFrame) -> pd.DataFrame:
        """Kısa raf ömürlü kritik ürünleri listeler."""
        
        kritik = siparis_plani[siparis_plani['raf_omru_gun'] <= 3].copy()
        kritik['oncelik'] = 'YÜKSEK'
        kritik.loc[kritik['raf_omru_gun'] == 2, 'oncelik'] = 'KRİTİK'
        
        return kritik[['urun_adi', 'raf_omru_gun', 'siparis_sikligi_aciklama', 
                      'siparis_miktari', 'birim', 'oncelik']]
    
    def haftalik_stok_onerisi(
        self,
        siparis_plani: pd.DataFrame,
        urun_listesi: List[str] = None
    ) -> pd.DataFrame:
        """
        Belirli ürünler için haftalık stok bulundurma önerisi hesaplar.
        
        Args:
            siparis_plani: Aylık sipariş planı DataFrame'i
            urun_listesi: Analiz edilecek ürün listesi (None ise tüm ürünler)
        
        Returns:
            Haftalık stok önerileri DataFrame'i
        """
        
        if urun_listesi:
            plan = siparis_plani[siparis_plani['urun_adi'].isin(urun_listesi)].copy()
        else:
            plan = siparis_plani.copy()
        
        oneriler = []
        
        for _, row in plan.iterrows():
            urun = row['urun_adi']
            gunluk_ort = row['gunluk_ortalama']
            raf_omru = row['raf_omru_gun']
            siparis_sikligi = row['siparis_sikligi_gun']
            birim = row['birim']
            kategori = row['kategori']
            
            # Haftalık satış tahmini (7 gün)
            haftalik_satis = gunluk_ort * 7
            
            # Haftada kaç sipariş verilmeli
            haftalik_siparis_sayisi = int(np.ceil(7 / siparis_sikligi))
            
            # Her siparişte alınacak miktar
            siparis_miktari = row['siparis_miktari']
            
            # Haftalık toplam sipariş miktarı
            haftalik_toplam_siparis = siparis_miktari * haftalik_siparis_sayisi
            
            # Güvenlik stoku (beklenmedik talep artışı için)
            guvenlik_stoku = gunluk_ort * 1.5  # 1.5 günlük ekstra stok
            
            # Minimum stok seviyesi (yeni sipariş tetikleyici)
            min_stok = gunluk_ort * siparis_sikligi * 0.3  # %30 kaldığında sipariş ver
            
            # Maksimum stok seviyesi (raf ömrü dikkate alınarak)
            max_stok = gunluk_ort * raf_omru * 0.9  # Raf ömrünün %90'ı kadar
            
            # Optimal stok seviyesi
            optimal_stok = (min_stok + max_stok) / 2
            
            # Haftalık sipariş günleri önerisi
            if siparis_sikligi == 1:
                siparis_gunleri = "Her gün"
            elif siparis_sikligi == 2:
                siparis_gunleri = "Pzt, Çrş, Cum, Paz"
            elif siparis_sikligi == 3:
                siparis_gunleri = "Pzt, Per, Paz"
            elif siparis_sikligi == 4:
                siparis_gunleri = "Pzt, Cum"
            else:
                siparis_gunleri = "Haftada 1 kez (Pazartesi)"
            
            oneriler.append({
                'urun_adi': urun,
                'kategori': kategori,
                'birim': birim,
                'raf_omru_gun': raf_omru,
                'gunluk_tahmini_satis': round(gunluk_ort, 1),
                'haftalik_tahmini_satis': round(haftalik_satis, 1),
                'haftalik_siparis_sayisi': haftalik_siparis_sayisi,
                'her_sipariste_miktar': round(siparis_miktari, 1),
                'haftalik_toplam_siparis': round(haftalik_toplam_siparis, 1),
                'min_stok_seviyesi': round(min_stok, 1),
                'optimal_stok_seviyesi': round(optimal_stok, 1),
                'max_stok_seviyesi': round(max_stok, 1),
                'guvenlik_stoku': round(guvenlik_stoku, 1),
                'siparis_gunleri': siparis_gunleri,
            })
        
        return pd.DataFrame(oneriler)
    
    def detayli_urun_raporu(self, siparis_plani: pd.DataFrame, urun_adi: str) -> dict:
        """
        Tek bir ürün için detaylı stok yönetimi raporu oluşturur.
        
        Args:
            siparis_plani: Aylık sipariş planı
            urun_adi: Analiz edilecek ürün adı
        
        Returns:
            Detaylı ürün raporu dictionary'si
        """
        
        urun = siparis_plani[siparis_plani['urun_adi'] == urun_adi].iloc[0]
        
        gunluk_ort = urun['gunluk_ortalama']
        raf_omru = urun['raf_omru_gun']
        siparis_sikligi = urun['siparis_sikligi_gun']
        
        rapor = {
            'urun_adi': urun_adi,
            'kategori': urun['kategori'],
            'birim': urun['birim'],
            'raf_omru_gun': raf_omru,
            'analiz': {
                'gunluk_ortalama_satis': round(gunluk_ort, 1),
                'haftalik_tahmini_satis': round(gunluk_ort * 7, 1),
                'aylik_tahmini_satis': round(urun['tahmini_aylik_satis'], 1),
            },
            'siparis_onerisi': {
                'siparis_sikligi': urun['siparis_sikligi_aciklama'],
                'her_sipariste_miktar': round(urun['siparis_miktari'], 1),
                'haftalik_siparis_sayisi': int(np.ceil(7 / siparis_sikligi)),
                'haftalik_toplam_miktar': round(urun['siparis_miktari'] * int(np.ceil(7 / siparis_sikligi)), 1),
            },
            'stok_seviyeleri': {
                'minimum': round(gunluk_ort * siparis_sikligi * 0.3, 1),
                'optimal': round(gunluk_ort * siparis_sikligi * 0.65, 1),
                'maksimum': round(gunluk_ort * raf_omru * 0.9, 1),
                'guvenlik_stoku': round(gunluk_ort * 1.5, 1),
            },
            'uyarilar': []
        }
        
        # Uyarılar ekle
        if raf_omru <= 2:
            rapor['uyarilar'].append(f"⚠️ KRİTİK: Raf ömrü çok kısa ({raf_omru} gün) - Günlük taze tedarik şart!")
        elif raf_omru <= 3:
            rapor['uyarilar'].append(f"⚡ DİKKAT: Kısa raf ömrü ({raf_omru} gün) - Sık sipariş gerekli")
        
        if gunluk_ort > 80:
            rapor['uyarilar'].append("🔥 YÜKSEK TALEP: Günlük satış yüksek, stok takibi önemli!")
        
        return rapor
    
    def haftalik_stok_ozeti_yazdir(self, haftalik_oneri: pd.DataFrame) -> str:
        """
        Haftalık stok önerisini formatlı metin olarak döndürür.
        """
        
        cizgi = "═" * 75
        ince_cizgi = "─" * 75
        
        metin = f"\n{cizgi}\n"
        metin += "          📦 HAFTALIK STOK BULUNDURMA ÖNERİLERİ\n"
        metin += f"{cizgi}\n\n"
        
        for _, row in haftalik_oneri.iterrows():
            metin += f"┌{'─' * 73}┐\n"
            metin += f"│  🥗 {row['urun_adi'].upper():^67} │\n"
            metin += f"├{'─' * 73}┤\n"
            metin += f"│  Kategori: {row['kategori']:<20} Raf Ömrü: {row['raf_omru_gun']} gün{' ' * 26}│\n"
            metin += f"├{'─' * 73}┤\n"
            metin += f"│  📊 TAHMİNİ SATIŞ                                                       │\n"
            metin += f"│     • Günlük: {row['gunluk_tahmini_satis']:>6.1f} {row['birim']:<10}                                    │\n"
            metin += f"│     • Haftalık: {row['haftalik_tahmini_satis']:>6.1f} {row['birim']:<10}                                  │\n"
            metin += f"├{'─' * 73}┤\n"
            metin += f"│  📦 SİPARİŞ ÖNERİSİ                                                     │\n"
            metin += f"│     • Sipariş Günleri: {row['siparis_gunleri']:<30}                │\n"
            metin += f"│     • Her Siparişte: {row['her_sipariste_miktar']:>6.1f} {row['birim']:<10}                           │\n"
            metin += f"│     • Haftalık Toplam: {row['haftalik_toplam_siparis']:>6.1f} {row['birim']:<10}                          │\n"
            metin += f"├{'─' * 73}┤\n"
            metin += f"│  📈 STOK SEVİYELERİ ({row['birim']})                                              │\n"
            metin += f"│     • Minimum (Sipariş tetikle): {row['min_stok_seviyesi']:>6.1f}                              │\n"
            metin += f"│     • Optimal (Hedef seviye):    {row['optimal_stok_seviyesi']:>6.1f}                              │\n"
            metin += f"│     • Maksimum (Üst limit):      {row['max_stok_seviyesi']:>6.1f}                              │\n"
            metin += f"│     • Güvenlik Stoku:            {row['guvenlik_stoku']:>6.1f}                              │\n"
            metin += f"└{'─' * 73}┘\n\n"
        
        return metin
