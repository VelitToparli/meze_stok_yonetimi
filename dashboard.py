"""
Nazlı'nın Meze Dükkanı - Akıllı Stok Yönetimi Dashboard
Streamlit ile interaktif görselleştirme
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from datetime import datetime

# Modülleri import et
from src.veri_olusturucu import MezeVeriOlusturucu
from src.tahminleme import MezeTahminleme
from src.stok_optimizasyonu import StokOptimizasyonu
from src.raporlama import MezeRaporlama

# Sayfa konfigürasyonu
st.set_page_config(
    page_title="Meze Stok Yönetimi",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Ay isimleri
AY_ISIMLERI = {
    1: 'Ocak', 2: 'Şubat', 3: 'Mart', 4: 'Nisan',
    5: 'Mayıs', 6: 'Haziran', 7: 'Temmuz', 8: 'Ağustos',
    9: 'Eylül', 10: 'Ekim', 11: 'Kasım', 12: 'Aralık'
}

# Renk paleti
RENKLER = {
    'ezme': '#FF6B6B',
    'yogurtlu': '#4ECDC4',
    'salata': '#45B7D1',
    'sebzeli': '#96CEB4',
    'baklagil': '#FFEAA7',
    'sarma': '#DDA0DD',
    'zeytinyagli': '#98D8C8'
}


@st.cache_data
def veri_yukle():
    """Satış verilerini yükle veya oluştur."""
    veri_yolu = 'data/satis_verileri.csv'
    
    if os.path.exists(veri_yolu):
        df = pd.read_csv(veri_yolu, parse_dates=['tarih'])
    else:
        # Veri yoksa oluştur
        os.makedirs('data', exist_ok=True)
        veri_olusturucu = MezeVeriOlusturucu()
        df = veri_olusturucu.veri_olustur('2024-01-01', '2025-12-31')
        veri_olusturucu.veriyi_kaydet(df, veri_yolu)
    
    return df


@st.cache_resource
def model_egit(df):
    """Tahminleme modelini eğit."""
    tahminleme = MezeTahminleme()
    model_sonuclari = tahminleme.model_egit(df)
    return tahminleme, model_sonuclari


def ana_sayfa(df):
    """Ana sayfa - Genel Bakış"""
    st.title("🥗 Nazlı'nın Meze Dükkanı - Stok Yönetimi Dashboard")
    st.markdown("---")

    # Özet metrikler
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📦 Toplam Ürün Çeşidi",
            value=df['urun_adi'].nunique()
        )
    
    with col2:
        st.metric(
            label="📊 Toplam Satış (Son Ay)",
            value=f"{df[df['ay'] == df['ay'].max()]['satis_miktari'].sum():,.0f}"
        )
    
    with col3:
        st.metric(
            label="📈 Günlük Ort. Satış",
            value=f"{df.groupby('tarih')['satis_miktari'].sum().mean():.0f}"
        )
    
    with col4:
        st.metric(
            label="🏷️ Kategori Sayısı",
            value=df['kategori'].nunique()
        )
    
    st.markdown("---")
    
    # Satış trendi
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📈 Aylık Satış Trendi")
        aylik_satis = df.groupby(['yil', 'ay'])['satis_miktari'].sum().reset_index()
        aylik_satis['tarih'] = pd.to_datetime(aylik_satis.rename(columns={'yil': 'year', 'ay': 'month'})[['year', 'month']].assign(day=1))
        
        fig = px.line(
            aylik_satis, 
            x='tarih', 
            y='satis_miktari',
            markers=True,
            labels={'satis_miktari': 'Toplam Satış', 'tarih': 'Tarih'}
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🥧 Kategori Dağılımı")
        kategori_satis = df.groupby('kategori')['satis_miktari'].sum().reset_index()
        
        fig = px.pie(
            kategori_satis, 
            values='satis_miktari', 
            names='kategori',
            color='kategori',
            color_discrete_map=RENKLER,
            hole=0.4
        )
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    
    # En çok satan ürünler
    st.subheader("🏆 En Çok Satan 10 Ürün")
    top_urunler = df.groupby('urun_adi')['satis_miktari'].sum().nlargest(10).reset_index()
    
    fig = px.bar(
        top_urunler.sort_values('satis_miktari'),
        x='satis_miktari',
        y='urun_adi',
        orientation='h',
        color='satis_miktari',
        color_continuous_scale='Viridis',
        labels={'satis_miktari': 'Toplam Satış', 'urun_adi': 'Ürün'}
    )
    fig.update_layout(height=400, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)


def satis_analizi(df):
    """Satış Analizi Sayfası"""
    st.title("📊 Satış Analizi")
    st.markdown("---")
    
    # Filtreler
    col1, col2, col3 = st.columns(3)
    
    with col1:
        secili_kategori = st.multiselect(
            "Kategori Seçin",
            options=df['kategori'].unique(),
            default=df['kategori'].unique()
        )
    
    with col2:
        secili_urunler = st.multiselect(
            "Ürün Seçin",
            options=df[df['kategori'].isin(secili_kategori)]['urun_adi'].unique(),
            default=[]
        )
    
    with col3:
        secili_yil = st.selectbox(
            "Yıl Seçin",
            options=sorted(df['yil'].unique(), reverse=True)
        )
    
    # Veri filtrele
    df_filtre = df[df['kategori'].isin(secili_kategori) & (df['yil'] == secili_yil)]
    if secili_urunler:
        df_filtre = df_filtre[df_filtre['urun_adi'].isin(secili_urunler)]
    
    st.markdown("---")
    
    # Mevsimsel analiz
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🌡️ Mevsimsel Satış Trendi")
        mevsim_data = df_filtre.groupby(['ay', 'kategori'])['satis_miktari'].mean().reset_index()
        mevsim_data['ay_adi'] = mevsim_data['ay'].map(AY_ISIMLERI)
        
        fig = px.line(
            mevsim_data,
            x='ay',
            y='satis_miktari',
            color='kategori',
            markers=True,
            color_discrete_map=RENKLER,
            labels={'satis_miktari': 'Ort. Günlük Satış', 'ay': 'Ay'}
        )
        fig.update_xaxes(
            tickvals=list(range(1, 13)),
            ticktext=[AY_ISIMLERI[i] for i in range(1, 13)]
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📅 Haftalık Satış Dağılımı")
        gun_isimleri = {0: 'Pzt', 1: 'Sal', 2: 'Çar', 3: 'Per', 4: 'Cum', 5: 'Cmt', 6: 'Paz'}
        hafta_data = df_filtre.groupby('gun')['satis_miktari'].mean().reset_index()
        hafta_data['gun_adi'] = hafta_data['gun'].map(gun_isimleri)
        
        fig = px.bar(
            hafta_data,
            x='gun_adi',
            y='satis_miktari',
            color='satis_miktari',
            color_continuous_scale='RdYlGn',
            labels={'satis_miktari': 'Ort. Satış', 'gun_adi': 'Gün'}
        )
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    # Heatmap - Ürün bazlı aylık satış
    st.subheader("🗺️ Ürün-Ay Satış Heatmap'i")
    
    pivot_data = df_filtre.groupby(['urun_adi', 'ay'])['satis_miktari'].mean().reset_index()
    pivot_table = pivot_data.pivot(index='urun_adi', columns='ay', values='satis_miktari')
    pivot_table.columns = [AY_ISIMLERI[c] for c in pivot_table.columns]
    
    fig = px.imshow(
        pivot_table,
        labels=dict(x="Ay", y="Ürün", color="Ort. Satış"),
        color_continuous_scale='YlOrRd',
        aspect='auto'
    )
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)


def tahminleme_sayfasi(df):
    """Tahminleme Sayfası"""
    st.title("🤖 Satış Tahminleri")
    st.markdown("---")
    
    # Model eğit
    with st.spinner("Model eğitiliyor..."):
        tahminleme, model_sonuclari = model_egit(df)
    
    # Hedef ay ve yıl seçimi
    col1, col2 = st.columns(2)
    
    with col1:
        hedef_ay = st.selectbox(
            "Tahmin Ayı",
            options=list(range(1, 13)),
            format_func=lambda x: AY_ISIMLERI[x],
            index=6  # Temmuz
        )
    
    with col2:
        hedef_yil = st.selectbox(
            "Tahmin Yılı",
            options=[2026, 2027],
            index=0
        )
    
    st.markdown("---")
    
    # Tahminleri hesapla
    with st.spinner("Tahminler hesaplanıyor..."):
        tahminler = tahminleme.aylik_tahmin(df, hedef_ay, hedef_yil)
    
    # Tahmin özeti
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="📊 Toplam Tahmini Satış",
            value=f"{tahminler['tahmini_aylik_satis'].sum():,.0f}"
        )
    
    with col2:
        st.metric(
            label="🔥 En Çok Satılacak",
            value=tahminler.iloc[0]['urun_adi']
        )
    
    with col3:
        st.metric(
            label="📉 En Az Satılacak",
            value=tahminler.iloc[-1]['urun_adi']
        )
    
    st.markdown("---")
    
    # Tahmin grafiği
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader(f"📈 {AY_ISIMLERI[hedef_ay]} {hedef_yil} - Tahmini Satışlar")
        
        fig = px.bar(
            tahminler.head(15),
            x='urun_adi',
            y='tahmini_aylik_satis',
            color='kategori',
            color_discrete_map=RENKLER,
            labels={'tahmini_aylik_satis': 'Tahmini Satış', 'urun_adi': 'Ürün'}
        )
        fig.update_layout(height=450, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🎯 Kategori Bazlı Tahminler")
        
        kategori_tahmin = tahminler.groupby('kategori')['tahmini_aylik_satis'].sum().reset_index()
        
        fig = px.pie(
            kategori_tahmin,
            values='tahmini_aylik_satis',
            names='kategori',
            color='kategori',
            color_discrete_map=RENKLER,
            hole=0.4
        )
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)
    
    # Model performansı
    st.subheader("🎓 Model Performans Metrikleri")
    
    model_df = pd.DataFrame([
        {'Ürün': urun, **metrik}
        for urun, metrik in model_sonuclari.items()
    ])
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = px.scatter(
            model_df,
            x='MAE',
            y='RMSE',
            size='Ortalama_Satis',
            color='MAE',
            hover_name='Ürün',
            color_continuous_scale='RdYlGn_r',
            labels={'MAE': 'Mean Absolute Error', 'RMSE': 'Root Mean Squared Error'}
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.dataframe(
            model_df.sort_values('MAE').head(10),
            hide_index=True,
            height=400
        )
    
    # Tahmin tablosu
    st.subheader("📋 Detaylı Tahmin Tablosu")
    st.dataframe(
        tahminler[['urun_adi', 'kategori', 'tahmini_aylik_satis', 'birim', 'raf_omru_gun']].rename(columns={
            'urun_adi': 'Ürün',
            'kategori': 'Kategori',
            'tahmini_aylik_satis': 'Tahmini Satış',
            'birim': 'Birim',
            'raf_omru_gun': 'Raf Ömrü (Gün)'
        }),
        hide_index=True,
        use_container_width=True
    )


def stok_optimizasyonu_sayfasi(df):
    """Stok Optimizasyonu Sayfası"""
    st.title("📦 Stok Optimizasyonu")
    st.markdown("---")
    
    # Model ve tahminler
    with st.spinner("Hesaplamalar yapılıyor..."):
        tahminleme, _ = model_egit(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            hedef_ay = st.selectbox(
                "Planlama Ayı",
                options=list(range(1, 13)),
                format_func=lambda x: AY_ISIMLERI[x],
                index=6
            )
        
        with col2:
            hedef_yil = st.selectbox(
                "Planlama Yılı",
                options=[2026, 2027]
            )
        
        tahminler = tahminleme.aylik_tahmin(df, hedef_ay, hedef_yil)
        
        # Stok optimizasyonu
        stok_opt = StokOptimizasyonu()
        siparis_plani = stok_opt.aylik_siparis_plani(tahminler, hedef_ay, hedef_yil)
    
    st.markdown("---")
    
    # Kritik ürünler uyarısı
    kritik = stok_opt.kritik_urunler(siparis_plani)
    if len(kritik) > 0:
        st.warning(f"⚠️ **{len(kritik)} adet kritik ürün var!** Kısa raf ömürlü ürünlere dikkat!")
        
        with st.expander("Kritik Ürünleri Gör"):
            st.dataframe(
                kritik.rename(columns={
                    'urun_adi': 'Ürün',
                    'raf_omru_gun': 'Raf Ömrü (Gün)',
                    'siparis_sikligi_aciklama': 'Sipariş Sıklığı',
                    'siparis_miktari': 'Sipariş Miktarı',
                    'birim': 'Birim',
                    'oncelik': 'Öncelik'
                }),
                hide_index=True,
                use_container_width=True
            )
    
    # Sipariş sıklığı dağılımı
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Sipariş Sıklığı Dağılımı")
        
        siklik_dagilim = siparis_plani.groupby('siparis_sikligi_aciklama').size().reset_index(name='Ürün Sayısı')
        
        fig = px.bar(
            siklik_dagilim,
            x='siparis_sikligi_aciklama',
            y='Ürün Sayısı',
            color='Ürün Sayısı',
            color_continuous_scale='Blues',
            labels={'siparis_sikligi_aciklama': 'Sipariş Sıklığı'}
        )
        fig.update_layout(height=350, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("🔥 Fire Analizi")
        
        fire_data = siparis_plani.nlargest(10, 'tahmini_fire')
        
        fig = px.bar(
            fire_data,
            x='urun_adi',
            y='tahmini_fire',
            color='tahmini_fire',
            color_continuous_scale='Reds',
            labels={'tahmini_fire': 'Tahmini Fire', 'urun_adi': 'Ürün'}
        )
        fig.update_layout(height=350, showlegend=False, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    # Raf ömrü vs sipariş sıklığı
    st.subheader("📦 Raf Ömrü ve Sipariş Stratejisi")
    
    fig = px.scatter(
        siparis_plani,
        x='raf_omru_gun',
        y='siparis_sikligi_gun',
        size='tahmini_aylik_satis',
        color='kategori',
        hover_name='urun_adi',
        color_discrete_map=RENKLER,
        labels={
            'raf_omru_gun': 'Raf Ömrü (Gün)',
            'siparis_sikligi_gun': 'Sipariş Sıklığı (Gün)',
            'tahmini_aylik_satis': 'Aylık Satış'
        }
    )
    fig.update_layout(height=450)
    st.plotly_chart(fig, use_container_width=True)
    
    # Sipariş planı tablosu
    st.subheader("📋 Detaylı Sipariş Planı")
    
    st.dataframe(
        siparis_plani[[
            'urun_adi', 'kategori', 'raf_omru_gun', 'tahmini_aylik_satis',
            'siparis_sikligi_aciklama', 'siparis_miktari', 'birim',
            'aylik_siparis_sayisi', 'toplam_siparis_miktari', 'tahmini_fire'
        ]].rename(columns={
            'urun_adi': 'Ürün',
            'kategori': 'Kategori',
            'raf_omru_gun': 'Raf Ömrü',
            'tahmini_aylik_satis': 'Tahmini Satış',
            'siparis_sikligi_aciklama': 'Sipariş Sıklığı',
            'siparis_miktari': 'Her Siparişte',
            'birim': 'Birim',
            'aylik_siparis_sayisi': 'Aylık Sipariş #',
            'toplam_siparis_miktari': 'Toplam Sipariş',
            'tahmini_fire': 'Tahmini Fire'
        }),
        hide_index=True,
        use_container_width=True,
        height=400
    )
    
    # CSV indirme
    csv = siparis_plani.to_csv(index=False, encoding='utf-8-sig')
    st.download_button(
        label="📥 Sipariş Planını İndir (CSV)",
        data=csv,
        file_name=f"siparis_plani_{hedef_ay}_{hedef_yil}.csv",
        mime="text/csv"
    )


def haftalik_stok_sayfasi(df):
    """Haftalık Stok Önerileri Sayfası"""
    st.title("📅 Haftalık Stok Önerileri")
    st.markdown("---")
    
    # Hesaplamalar
    with st.spinner("Hesaplamalar yapılıyor..."):
        tahminleme, _ = model_egit(df)
        
        col1, col2 = st.columns(2)
        
        with col1:
            hedef_ay = st.selectbox(
                "Ay",
                options=list(range(1, 13)),
                format_func=lambda x: AY_ISIMLERI[x],
                index=6
            )
        
        with col2:
            hedef_yil = st.selectbox(
                "Yıl",
                options=[2026, 2027]
            )
        
        tahminler = tahminleme.aylik_tahmin(df, hedef_ay, hedef_yil)
        stok_opt = StokOptimizasyonu()
        siparis_plani = stok_opt.aylik_siparis_plani(tahminler, hedef_ay, hedef_yil)
    
    st.markdown("---")
    
    # Ürün seçimi
    secili_urunler = st.multiselect(
        "Detaylı analiz için ürün seçin",
        options=siparis_plani['urun_adi'].tolist(),
        default=[]
    )
    
    if secili_urunler:
        st.markdown("---")
        
        # Her ürün için kart
        for urun in secili_urunler:
            urun_veri = siparis_plani[siparis_plani['urun_adi'] == urun].iloc[0]
            
            with st.container():
                st.subheader(f"🥗 {urun}")
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Raf Ömrü", f"{urun_veri['raf_omru_gun']} gün")
                
                with col2:
                    st.metric("Sipariş Sıklığı", urun_veri['siparis_sikligi_aciklama'])
                
                with col3:
                    st.metric("Her Siparişte", f"{urun_veri['siparis_miktari']} {urun_veri['birim']}")
                
                with col4:
                    st.metric("Aylık Toplam", f"{urun_veri['toplam_siparis_miktari']} {urun_veri['birim']}")
                
                # Haftalık detay
                haftalik_toplam = urun_veri['toplam_siparis_miktari'] / 4
                
                # Progress bar - raf ömrü riski
                risk = 1 - (urun_veri['raf_omru_gun'] / 7)
                st.progress(risk, text=f"Fire Riski: {risk*100:.0f}%")
                
                st.markdown("---")
    
    # Tüm ürünler için özet tablo
    st.subheader("📊 Tüm Ürünler - Haftalık Stok Özeti")
    
    # Haftalık stok hesapla
    siparis_plani['haftalik_siparis_sayisi'] = (siparis_plani['aylik_siparis_sayisi'] / 4).apply(lambda x: max(1, round(x)))
    siparis_plani['haftalik_toplam'] = siparis_plani['siparis_miktari'] * siparis_plani['haftalik_siparis_sayisi']
    siparis_plani['min_stok'] = siparis_plani['gunluk_ortalama'] * 1.5
    siparis_plani['max_stok'] = siparis_plani['gunluk_ortalama'] * siparis_plani['raf_omru_gun']
    
    st.dataframe(
        siparis_plani[[
            'urun_adi', 'kategori', 'raf_omru_gun', 
            'haftalik_siparis_sayisi', 'siparis_miktari', 'haftalik_toplam',
            'min_stok', 'max_stok', 'birim'
        ]].rename(columns={
            'urun_adi': 'Ürün',
            'kategori': 'Kategori',
            'raf_omru_gun': 'Raf Ömrü',
            'haftalik_siparis_sayisi': 'Haftalık Sipariş #',
            'siparis_miktari': 'Her Siparişte',
            'haftalik_toplam': 'Haftalık Toplam',
            'min_stok': 'Min Stok',
            'max_stok': 'Max Stok',
            'birim': 'Birim'
        }).round(1),
        hide_index=True,
        use_container_width=True,
        height=500
    )


def main():
    """Ana uygulama."""
    
    # Sidebar
    st.sidebar.image("https://img.icons8.com/color/96/000000/salad.png", width=80)
    st.sidebar.title("Meze Stok Yönetimi")
    st.sidebar.markdown("---")
    
    # Sayfa seçimi
    sayfa = st.sidebar.radio(
        "Sayfa Seçin",
        options=[
            "🏠 Ana Sayfa",
            "📊 Satış Analizi",
            "🤖 Tahminleme",
            "📦 Stok Optimizasyonu",
            "📅 Haftalık Stok Önerileri"
        ]
    )
    
    # Veriyi yükle
    df = veri_yukle()
    
    st.sidebar.markdown("---")
    st.sidebar.caption(f"📊 Toplam {len(df):,} kayıt")
    st.sidebar.caption(f"📅 {df['tarih'].min().strftime('%d/%m/%Y')} - {df['tarih'].max().strftime('%d/%m/%Y')}")
    
    # Sayfa yönlendirme
    if sayfa == "🏠 Ana Sayfa":
        ana_sayfa(df)
    elif sayfa == "📊 Satış Analizi":
        satis_analizi(df)
    elif sayfa == "🤖 Tahminleme":
        tahminleme_sayfasi(df)
    elif sayfa == "📦 Stok Optimizasyonu":
        stok_optimizasyonu_sayfasi(df)
    elif sayfa == "📅 Haftalık Stok Önerileri":
        haftalik_stok_sayfasi(df)


if __name__ == "__main__":
    main()
