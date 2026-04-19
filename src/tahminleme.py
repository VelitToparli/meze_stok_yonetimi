import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings
warnings.filterwarnings('ignore')

class MezeTahminleme:
    """Meze satış tahminleme sınıfı."""
    
    def __init__(self):
        self.modeller = {}
        self.label_encoders = {}
        self.ozellik_kolonlari = ['ay', 'gun', 'hafta', 'kategori_encoded']
    
    def veri_hazirla(self, df: pd.DataFrame) -> pd.DataFrame:
        """Veriyi model eğitimi için hazırlar."""
        
        df_hazir = df.copy()
        
        # Kategori encoding
        if 'kategori' not in self.label_encoders:
            self.label_encoders['kategori'] = LabelEncoder()
            df_hazir['kategori_encoded'] = self.label_encoders['kategori'].fit_transform(df['kategori'])
        else:
            df_hazir['kategori_encoded'] = self.label_encoders['kategori'].transform(df['kategori'])
        
        return df_hazir
    
    def model_egit(self, df: pd.DataFrame) -> dict:
        """Her ürün için ayrı model eğitir."""
        
        df_hazir = self.veri_hazirla(df)
        sonuclar = {}
        
        for urun in df['urun_adi'].unique():
            urun_verisi = df_hazir[df_hazir['urun_adi'] == urun]
            
            X = urun_verisi[self.ozellik_kolonlari]
            y = urun_verisi['satis_miktari']
            
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42
            )
            
            # Random Forest modeli
            model = RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
            model.fit(X_train, y_train)
            
            # Model değerlendirme
            y_pred = model.predict(X_test)
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            
            self.modeller[urun] = model
            sonuclar[urun] = {
                'MAE': round(mae, 2),
                'RMSE': round(rmse, 2),
                'Ortalama_Satis': round(y.mean(), 2)
            }
        
        return sonuclar
    
    def tahmin_yap(self, urun: str, ay: int, gun: int, hafta: int, kategori: str) -> float:
        """Belirli bir ürün için satış tahmini yapar."""
        
        if urun not in self.modeller:
            raise ValueError(f"'{urun}' için eğitilmiş model bulunamadı.")
        
        kategori_encoded = self.label_encoders['kategori'].transform([kategori])[0]
        
        X = pd.DataFrame([[ay, gun, hafta, kategori_encoded]], 
                        columns=self.ozellik_kolonlari)
        
        tahmin = self.modeller[urun].predict(X)[0]
        return max(0, round(tahmin, 1))
    
    def aylik_tahmin(self, df: pd.DataFrame, hedef_ay: int, hedef_yil: int) -> pd.DataFrame:
        """Belirli bir ay için tüm ürünlerin tahminini yapar."""
        
        tahminler = []
        
        # O ayın günlerini oluştur
        if hedef_ay == 12:
            sonraki_ay = 1
            sonraki_yil = hedef_yil + 1
        else:
            sonraki_ay = hedef_ay + 1
            sonraki_yil = hedef_yil
        
        baslangic = pd.Timestamp(year=hedef_yil, month=hedef_ay, day=1)
        bitis = pd.Timestamp(year=sonraki_yil, month=sonraki_ay, day=1) - pd.Timedelta(days=1)
        tarihler = pd.date_range(start=baslangic, end=bitis, freq='D')
        
        urun_bilgileri = df.groupby('urun_adi').first()[['kategori', 'birim', 'raf_omru_gun']].to_dict('index')
        
        for urun, bilgi in urun_bilgileri.items():
            aylik_toplam = 0
            
            for tarih in tarihler:
                tahmin = self.tahmin_yap(
                    urun=urun,
                    ay=tarih.month,
                    gun=tarih.dayofweek,
                    hafta=tarih.isocalendar()[1],
                    kategori=bilgi['kategori']
                )
                aylik_toplam += tahmin
            
            tahminler.append({
                'urun_adi': urun,
                'kategori': bilgi['kategori'],
                'ay': hedef_ay,
                'yil': hedef_yil,
                'tahmini_aylik_satis': round(aylik_toplam, 1),
                'birim': bilgi['birim'],
                'raf_omru_gun': bilgi['raf_omru_gun']
            })
        
        return pd.DataFrame(tahminler).sort_values('tahmini_aylik_satis', ascending=False)
    
    def mevsimsel_analiz(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ürünlerin mevsimsel satış analizini yapar."""
        
        analiz = df.groupby(['urun_adi', 'ay']).agg({
            'satis_miktari': ['mean', 'std', 'sum'],
            'kategori': 'first',
            'birim': 'first'
        }).round(2)
        
        analiz.columns = ['ortalama_satis', 'std_satis', 'toplam_satis', 'kategori', 'birim']
        analiz = analiz.reset_index()
        
        # Her ürün için en yüksek satış ayını bul
        en_yuksek = analiz.loc[analiz.groupby('urun_adi')['ortalama_satis'].idxmax()]
        en_yuksek['aciklama'] = 'En yüksek satış ayı'
        
        return analiz, en_yuksek
