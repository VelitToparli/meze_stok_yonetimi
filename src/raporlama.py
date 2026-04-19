import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Optional
import os

class MezeRaporlama:
    """Görselleştirme ve raporlama sınıfı."""
    
    def __init__(self, cikti_klasoru: str = 'raporlar'):
        self.cikti_klasoru = cikti_klasoru
        os.makedirs(cikti_klasoru, exist_ok=True)
        
        # Türkçe karakter desteği
        plt.rcParams['font.family'] = 'DejaVu Sans'
        plt.rcParams['figure.figsize'] = (12, 8)
        
        # Ay isimleri
        self.ay_isimleri = {
            1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
            5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
            9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
        }
    
    def mevsimsel_satis_grafigi(self, df: pd.DataFrame, kaydet: bool = True):
        """Kategorilere göre mevsimsel satış grafiği."""
        
        fig, ax = plt.subplots(figsize=(14, 8))
        
        kategori_aylik = df.groupby(['kategori', 'ay'])['satis_miktari'].mean().reset_index()
        kategori_pivot = kategori_aylik.pivot(index='ay', columns='kategori', values='satis_miktari')
        
        kategori_pivot.plot(kind='line', marker='o', ax=ax, linewidth=2)
        
        ax.set_xlabel('Ay', fontsize=12)
        ax.set_ylabel('Ortalama Günlük Satış', fontsize=12)
        ax.set_title('İzmir Meze Dükkanı - Kategorilere Göre Mevsimsel Satış Trendi', fontsize=14)
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels([self.ay_isimleri[i] for i in range(1, 13)], rotation=45)
        ax.legend(title='Kategori', bbox_to_anchor=(1.05, 1), loc='upper left')
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if kaydet:
            plt.savefig(f'{self.cikti_klasoru}/mevsimsel_satis.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def en_cok_satan_urunler(self, df: pd.DataFrame, ay: Optional[int] = None, top_n: int = 10):
        """En çok satan ürünlerin grafiği."""
        
        fig, ax = plt.subplots(figsize=(12, 8))
        
        if ay:
            df_filtre = df[df['ay'] == ay]
            baslik = f'{self.ay_isimleri[ay]} Ayı - En Çok Satan {top_n} Ürün'
        else:
            df_filtre = df
            baslik = f'Tüm Dönem - En Çok Satan {top_n} Ürün'
        
        urun_satis = df_filtre.groupby('urun_adi')['satis_miktari'].sum().nlargest(top_n)
        
        colors = sns.color_palette('viridis', len(urun_satis))
        bars = ax.barh(urun_satis.index, urun_satis.values, color=colors)
        
        ax.set_xlabel('Toplam Satış Miktarı', fontsize=12)
        ax.set_title(baslik, fontsize=14)
        ax.invert_yaxis()
        
        # Değerleri bar üzerine yaz
        for bar, val in zip(bars, urun_satis.values):
            ax.text(val + 0.5, bar.get_y() + bar.get_height()/2, 
                   f'{val:,.0f}', va='center', fontsize=10)
        
        plt.tight_layout()
        plt.savefig(f'{self.cikti_klasoru}/en_cok_satan.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def siparis_plani_tablosu(self, siparis_plani: pd.DataFrame, ay: int, yil: int):
        """Sipariş planını tablo olarak görselleştirir."""
        
        fig, ax = plt.subplots(figsize=(16, 10))
        ax.axis('tight')
        ax.axis('off')
        
        # Tablo için sütunları seç
        tablo_kolonlar = ['urun_adi', 'raf_omru_gun', 'siparis_sikligi_aciklama', 
                         'siparis_miktari', 'birim', 'aylik_siparis_sayisi']
        tablo_verisi = siparis_plani[tablo_kolonlar].copy()
        tablo_verisi.columns = ['Ürün', 'Raf Ömrü (Gün)', 'Sipariş Sıklığı', 
                                'Her Siparişte', 'Birim', 'Aylık Sipariş Sayısı']
        
        tablo = ax.table(
            cellText=tablo_verisi.values,
            colLabels=tablo_verisi.columns,
            cellLoc='center',
            loc='center',
            colColours=['#4CAF50'] * len(tablo_verisi.columns)
        )
        
        tablo.auto_set_font_size(False)
        tablo.set_fontsize(9)
        tablo.scale(1.2, 1.5)
        
        # Başlık hücreleri için beyaz yazı
        for key, cell in tablo.get_celld().items():
            if key[0] == 0:
                cell.set_text_props(color='white', fontweight='bold')
        
        plt.title(f'{self.ay_isimleri[ay]} {yil} - Sipariş Planı', fontsize=16, pad=20)
        plt.savefig(f'{self.cikti_klasoru}/siparis_plani_{ay}_{yil}.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def fire_analizi(self, siparis_plani: pd.DataFrame):
        """Fire analizi grafiği."""
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Sol: Fire miktarları
        fire_data = siparis_plani.nlargest(10, 'tahmini_fire')
        colors = ['red' if x > 5 else 'orange' if x > 2 else 'green' 
                  for x in fire_data['tahmini_fire']]
        
        ax1.barh(fire_data['urun_adi'], fire_data['tahmini_fire'], color=colors)
        ax1.set_xlabel('Tahmini Fire Miktarı')
        ax1.set_title('En Yüksek Fire Riski Olan Ürünler')
        ax1.invert_yaxis()
        
        # Sağ: Fire yüzdesi
        siparis_plani['fire_yuzdesi'] = (siparis_plani['tahmini_fire'] / 
                                          siparis_plani['toplam_siparis_miktari'] * 100)
        fire_yuzde = siparis_plani.nlargest(10, 'fire_yuzdesi')
        
        ax2.barh(fire_yuzde['urun_adi'], fire_yuzde['fire_yuzdesi'], color='coral')
        ax2.set_xlabel('Fire Yüzdesi (%)')
        ax2.set_title('Fire Yüzdesi En Yüksek Ürünler')
        ax2.invert_yaxis()
        
        plt.tight_layout()
        plt.savefig(f'{self.cikti_klasoru}/fire_analizi.png', dpi=150, bbox_inches='tight')
        plt.close()
    
    def ozet_rapor_olustur(self, siparis_plani: pd.DataFrame, ay: int, yil: int) -> str:
        """Metin tabanlı özet rapor oluşturur."""
        
        ay_adi = self.ay_isimleri[ay]
        
        rapor = f"""
══════════════════════════════════════════════════════════════════════
           İZMİR MEZE DÜKKANI - STOK YÖNETİMİ RAPORU                  
                    {ay_adi} {yil}                                    
══════════════════════════════════════════════════════════════════════

📊 GENEL ÖZET
{'─' * 60}
• Toplam Ürün Sayısı: {len(siparis_plani)}
• Tahmini Toplam Aylık Satış: {siparis_plani['tahmini_aylik_satis'].sum():,.0f} birim
• Toplam Sipariş Miktarı: {siparis_plani['toplam_siparis_miktari'].sum():,.0f} birim
• Tahmini Fire: {siparis_plani['tahmini_fire'].sum():,.1f} birim

🔥 EN ÇOK SATILAN 5 ÜRÜN
{'─' * 60}
"""
        for i, row in siparis_plani.head(5).iterrows():
            rapor += f"  {row['urun_adi']}: {row['tahmini_aylik_satis']:,.0f} {row['birim']}\n"
        
        rapor += f"""
⚠️ KRİTİK ÜRÜNLER (Raf Ömrü ≤ 3 Gün)
{'─' * 60}
"""
        kritik = siparis_plani[siparis_plani['raf_omru_gun'] <= 3]
        for _, row in kritik.iterrows():
            rapor += f"  • {row['urun_adi']} ({row['raf_omru_gun']} gün) - {row['siparis_sikligi_aciklama']}\n"
        
        rapor += f"""
📦 SİPARİŞ SIKLIĞI ÖZETİ
{'─' * 60}
"""
        siklik_ozet = siparis_plani.groupby('siparis_sikligi_aciklama').size()
        for siklik, sayi in siklik_ozet.items():
            rapor += f"  • {siklik}: {sayi} ürün\n"
        
        rapor += f"""
{'═' * 70}
Rapor Tarihi: {pd.Timestamp.now().strftime('%d.%m.%Y %H:%M')}
"""
        
        # Raporu dosyaya kaydet
        with open(f'{self.cikti_klasoru}/ozet_rapor_{ay}_{yil}.txt', 'w', encoding='utf-8') as f:
            f.write(rapor)
        
        return rapor
