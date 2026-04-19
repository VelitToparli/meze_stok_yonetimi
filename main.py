import pandas as pd
import os
from src.veri_olusturucu import MezeVeriOlusturucu
from src.tahminleme import MezeTahminleme
from src.stok_optimizasyonu import StokOptimizasyonu
from src.raporlama import MezeRaporlama

def main():
    print("=" * 70)
    print("    İZMİR MEZE DÜKKANI - AKILLI STOK YÖNETİMİ SİSTEMİ")
    print("=" * 70)
    
    # Klasörleri oluştur
    os.makedirs('data', exist_ok=True)
    os.makedirs('raporlar', exist_ok=True)
    
    # 1. VERİ OLUŞTURMA
    print("\n📊 1. Sentetik Satış Verisi Oluşturuluyor...")
    veri_olusturucu = MezeVeriOlusturucu()
    
    # 2 yıllık veri oluştur
    df = veri_olusturucu.veri_olustur(
        baslangic_tarihi='2024-01-01',
        bitis_tarihi='2025-12-31'
    )
    veri_olusturucu.veriyi_kaydet(df, 'data/satis_verileri.csv')
    print(f"   ✓ {len(df)} satır veri oluşturuldu")
    
    # 2. TAHMİNLEME MODELİ
    print("\n🤖 2. Tahminleme Modelleri Eğitiliyor...")
    tahminleme = MezeTahminleme()
    model_sonuclari = tahminleme.model_egit(df)
    
    print("   Model Performansları (ilk 5 ürün):")
    for i, (urun, metrik) in enumerate(list(model_sonuclari.items())[:5]):
        print(f"   • {urun}: MAE={metrik['MAE']}, RMSE={metrik['RMSE']}")
    
    # 3. TAHMİNLER
    print("\n📈 3. Gelecek Ay İçin Tahminler Hesaplanıyor...")
    hedef_ay = 7  # Temmuz - yaz sezonu
    hedef_yil = 2026
    
    tahminler = tahminleme.aylik_tahmin(df, hedef_ay, hedef_yil)
    print(f"   ✓ Temmuz {hedef_yil} için {len(tahminler)} ürün tahmini yapıldı")
    
    # En çok satılacak 5 ürün
    print("\n   🔥 En Çok Satılacak 5 Ürün:")
    for _, row in tahminler.head(5).iterrows():
        print(f"   • {row['urun_adi']}: {row['tahmini_aylik_satis']:.0f} {row['birim']}")
    
    # 4. STOK OPTİMİZASYONU
    print("\n📦 4. Stok Optimizasyonu ve Sipariş Planı...")
    stok_opt = StokOptimizasyonu()
    siparis_plani = stok_opt.aylik_siparis_plani(tahminler, hedef_ay, hedef_yil)
    
    print("\n   Sipariş Planı Özeti (İlk 5 Ürün):")
    print("   " + "-" * 65)
    for _, row in siparis_plani.head(5).iterrows():
        print(f"   • {row['urun_adi']}: {row['siparis_sikligi_aciklama']} - "
              f"Her seferinde {row['siparis_miktari']} {row['birim']}")
    
    # Kritik ürünler
    kritik = stok_opt.kritik_urunler(siparis_plani)
    print(f"\n   ⚠️ Kritik Ürünler ({len(kritik)} adet - kısa raf ömürlü):")
    for _, row in kritik.iterrows():
        print(f"   • {row['urun_adi']} - {row['oncelik']} - {row['siparis_sikligi_aciklama']}")
    
    # 4.1 HAFTALIK STOK ÖNERİLERİ (Cacık, Haydari, Patlıcan Salatası)
    print("\n" + "=" * 70)
    print("    📦 HAFTALIK STOK BULUNDURMA ÖNERİLERİ")
    print("=" * 70)
    
    oncelikli_urunler = ['Cacık', 'Haydari', 'Patlıcan Salatası']
    haftalik_oneri = stok_opt.haftalik_stok_onerisi(siparis_plani, oncelikli_urunler)
    
    # Detaylı haftalık öneri yazdır
    print(stok_opt.haftalik_stok_ozeti_yazdir(haftalik_oneri))
    
    # Her ürün için detaylı rapor
    print("\n   📋 DETAYLI ÜRÜN ANALİZLERİ:")
    print("   " + "-" * 65)
    for urun in oncelikli_urunler:
        detay = stok_opt.detayli_urun_raporu(siparis_plani, urun)
        print(f"\n   🥗 {urun}:")
        print(f"      • Haftalık sipariş: {detay['siparis_onerisi']['haftalik_siparis_sayisi']} kez")
        print(f"      • Her seferinde: {detay['siparis_onerisi']['her_sipariste_miktar']} {detay['birim']}")
        print(f"      • Haftalık toplam: {detay['siparis_onerisi']['haftalik_toplam_miktar']} {detay['birim']}")
        print(f"      • Stokta bulundur: Min {detay['stok_seviyeleri']['minimum']} - Max {detay['stok_seviyeleri']['maksimum']} {detay['birim']}")
        if detay['uyarilar']:
            for uyari in detay['uyarilar']:
                print(f"      {uyari}")
    
    # Haftalık öneriyi Excel'e ekle
    haftalik_oneri.to_excel
    
    # 5. RAPORLAMA
    print("\n📊 5. Raporlar ve Grafikler Oluşturuluyor...")
    raporlama = MezeRaporlama()
    
    # Mevsimsel satış grafiği
    print("   • Mevsimsel satış grafiği...")
    raporlama.mevsimsel_satis_grafigi(df)
    
    # En çok satan ürünler
    print("   • En çok satan ürünler grafiği...")
    raporlama.en_cok_satan_urunler(df, ay=7, top_n=10)
    
    # Fire analizi
    print("   • Fire analizi grafiği...")
    raporlama.fire_analizi(siparis_plani)
    
    # Sipariş planı tablosu
    print("   • Sipariş planı tablosu...")
    raporlama.siparis_plani_tablosu(siparis_plani, hedef_ay, hedef_yil)
    
    # Özet rapor
    print("   • Özet rapor...")
    rapor = raporlama.ozet_rapor_olustur(siparis_plani, hedef_ay, hedef_yil)
    print(rapor)
    
    # Sonuçları Excel'e kaydet
    print("\n💾 6. Sonuçlar Kaydediliyor...")
    with pd.ExcelWriter('raporlar/stok_yonetimi_raporu.xlsx', engine='openpyxl') as writer:
        tahminler.to_excel(writer, sheet_name='Tahminler', index=False)
        siparis_plani.to_excel(writer, sheet_name='Siparis_Plani', index=False)
        kritik.to_excel(writer, sheet_name='Kritik_Urunler', index=False)
    
    print("   ✓ Tüm raporlar 'raporlar/' klasörüne kaydedildi")
    
    print("\n" + "=" * 70)
    print("    PROJE TAMAMLANDI!")
    print("=" * 70)

if __name__ == "__main__":
    main()
