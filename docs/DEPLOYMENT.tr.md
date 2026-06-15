# Streamlit Community Cloud Dağıtımı

[English](DEPLOYMENT.md)

## Dağıtım modeli

`INVOICEFLOW_API_URL` tanımlı değilse Streamlit süreci, pakete dahil FastAPI backend'ini
otomatik başlatır. Böylece dashboard'un kullandığı API sınırı korunurken dışarıya tek bir
Community Cloud uygulaması dağıtılır.

Community Cloud şunları otomatik kurar:

- `requirements.txt` içindeki Python paketleri
- `packages.txt` içindeki Tesseract ve İngilizce/Türkçe dil paketleri
- `.streamlit/config.toml` içindeki Streamlit teması

## GitHub'dan deploy

1. Depoyu GitHub'a push edin.
2. [Streamlit Community Cloud](https://share.streamlit.io/) hesabınıza girin.
3. **Create app** seçeneğini açın.
4. `rubytaken/InvoiceFlow-AI` deposunu seçin.
5. Branch olarak `main` seçin.
6. **Main file path** alanına `dashboard/streamlit_app.py` yazın.
7. Gelişmiş ayarlarda Python `3.11` seçin.
8. İsteğe bağlı secret'ları ekleyin.
9. Deploy işlemini başlatıp bağımlılık kurulumunun tamamlanmasını bekleyin.

Bu dağıtım modelinde `INVOICEFLOW_API_URL` tanımlamayın.

## İsteğe bağlı secret'lar

Secret'ları Community Cloud uygulama ayarlarına ekleyin. Kök seviyedeki Streamlit
secret'ları uygulamaya ortam değişkeni olarak sunulur.

```toml
INVOICEFLOW_NVIDIA_API_KEY = "anahtarinizi_yazin"
INVOICEFLOW_NVIDIA_MODEL = "mistralai/mistral-medium-3.5-128b"
INVOICEFLOW_NVIDIA_VISION_MODEL = "minimaxai/minimax-m3"
```

Kalıcı veritabanı kayıtları için:

```toml
INVOICEFLOW_DATABASE_URL = "postgresql+psycopg://kullanici:sifre@sunucu/veritabani"
```

Sağlayıcınızın istediği TLS destekli bağlantı adresini kullanın. Bu değerleri commit etmeyin.

## Kalıcılık

Community Cloud depolama alanı geçicidir:

- SQLite kayıtları yeniden başlatma veya deploy sonrasında kaybolabilir.
- Yüklenen dosyalar ve oluşturulan çıktılar kaybolabilir.
- PostgreSQL, yapılandırılmış kayıtları kalıcı yapar.
- Orijinal dosyaların kalıcılığı için object storage entegrasyonu gerekir.

Varsayılan yapılandırma herkese açık portföy demosu için uygundur. Tüm dosyaların sunucuda
kalması gerekiyorsa Docker Compose ile self-host önerilir.

## Dağıtımı doğrulama

1. **Overview** sayfasını açın ve API durum rozetinin yeşil olduğunu kontrol edin.
2. Sidebar üzerinden EN ve TR arasında geçiş yapın.
3. Metin içeren bir PDF ve görsel fatura yükleyin.
4. Çıkarılan alanların, uyarıların ve güven puanlarının görüntülendiğini doğrulayın.
5. Documents, Analytics, Anomalies ve Export sayfalarını açın.
6. JSON, CSV ve Excel çıktıları indirin.

## Sorun giderme

**Uygulama API'ye bağlanamıyor**

Community Cloud secret'larından `INVOICEFLOW_API_URL` değerini kaldırın ve uygulamayı yeniden
başlatın.

**Tesseract dil hatası**

Deploy loglarında `packages.txt` kurulumunu kontrol edin. Dosya depo kökünde kalmalı ve
`tesseract-ocr-eng` ile `tesseract-ocr-tur` paketlerini içermelidir.

**Büyük yüklemede uygulama yeniden başlıyor**

Daha küçük dosyalar kullanın, batch boyutunu azaltın veya daha fazla bellek ve depolama için
Docker ile self-host edin. Varsayılan dosya yükleme sınırı 10 MB'dir.

**Veriler kayboldu**

Geçici hosting üzerindeki varsayılan SQLite yapılandırmasında bu beklenen bir durumdur.
Kalıcı kayıtlar için PostgreSQL yapılandırın.

## Resmi kaynaklar

- [Community Cloud'a uygulama dağıtma](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
- [Uygulama bağımlılıkları](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies)
- [Secret yönetimi](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)
