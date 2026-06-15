# InvoiceFlow AI

[![CI](https://github.com/rubytaken/InvoiceFlow-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/rubytaken/InvoiceFlow-AI/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB.svg)](https://www.python.org/)
[![Lisans: MIT](https://img.shields.io/badge/Lisans-MIT-yellow.svg)](LICENSE)

[English README](README.md)

InvoiceFlow AI; PDF ve görsel faturaları incelenebilir finans kayıtlarına dönüştürür. PDF
metin çıkarma, OpenCV ön işleme, Tesseract OCR, kural tabanlı alan çıkarma, isteğe bağlı
NVIDIA NIM analizi, doğrulama, güven puanı, analitik ve dışa aktarma özelliklerini iki dilli
bir Streamlit panelinde birleştirir.

## Öne Çıkanlar

- İngilizce ve Türkçe dashboard
- PDF, PNG, JPG ve JPEG yükleme
- PDF metni çıkarma ve gerektiğinde OCR
- Türkçe ve İngilizce Tesseract dil desteği
- Fatura, fiş ve bilinmeyen belge sınıflandırması
- Firma, numara, tarih, vergi, toplam, para birimi ve satır kalemi çıkarma
- İnsan incelemesi ve düzeltme geçmişi
- Validasyon uyarıları, güven puanları ve anomali tespiti
- JSON, CSV ve çok sayfalı Excel dışa aktarma
- OpenAPI dokümantasyonlu FastAPI backend
- Gömülü API ile tek komutlu yerel Streamlit çalıştırma
- Docker Compose ve Streamlit Community Cloud desteği

## Mimari

```mermaid
flowchart LR
    U["Kullanıcı"] --> UI["Streamlit dashboard"]
    UI --> API["FastAPI API"]
    API --> OCR["PDF metni + OpenCV + Tesseract"]
    OCR --> EX["Kurallar + isteğe bağlı NVIDIA NIM"]
    EX --> VA["Doğrulama + güven puanı"]
    VA --> DB[("SQLite / PostgreSQL")]
    DB --> UI
```

`INVOICEFLOW_API_URL` boş olduğunda Streamlit, FastAPI uygulamasını aynı süreç içinde
başlatır. Docker Compose ise dashboard ve API'yi ayrı servisler olarak çalıştırabilir.

## Hızlı Kurulum

### Gereksinimler

- Python 3.11
- Tesseract OCR
- Git

### 1. Depoyu klonlayın ve bağımlılıkları kurun

```bash
git clone https://github.com/rubytaken/InvoiceFlow-AI.git
cd InvoiceFlow-AI
python -m venv .venv
```

Sanal ortamı etkinleştirin:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS veya Linux
source .venv/bin/activate
```

Bağımlılıkları kurun:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Geliştirme yapacaksanız bunun yerine `requirements-dev.txt` kurun.

### 2. Tesseract kurun

**Windows**

[UB Mannheim Tesseract paketini](https://github.com/UB-Mannheim/tesseract/wiki) kurun.
Tesseract `PATH` içinde değilse `.env` dosyasında çalıştırılabilir dosya yolunu ayarlayın.
Proje içine İngilizce ve Türkçe dil dosyalarını kurmak için:

```powershell
python scripts/install_tesseract_languages.py
```

Ardından `.env` içindeki `INVOICEFLOW_TESSDATA_DIR=data/tessdata` satırını etkinleştirin.

**Ubuntu veya Debian**

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-tur
```

**macOS**

```bash
brew install tesseract tesseract-lang
```

### 3. Yapılandırın

Yerel SQLite kullanımı için yapılandırma isteğe bağlıdır:

```powershell
# Windows
Copy-Item .env.example .env
```

```bash
# macOS veya Linux
cp .env.example .env
```

Gömülü API için `INVOICEFLOW_API_URL` değerini boş bırakın. NVIDIA analizi isteğe bağlıdır:

```env
INVOICEFLOW_NVIDIA_API_KEY=anahtariniz
```

`.env` dosyasını veya gerçek fatura verilerini commit etmeyin.

### 4. Çalıştırın

```bash
python -m streamlit run dashboard/streamlit_app.py
```

<http://localhost:8501> adresini açın. API otomatik olarak, normalde
<http://localhost:8000> adresinde başlar. API dokümanları
<http://localhost:8000/docs> adresindedir.

Windows kısayolu:

```powershell
.\scripts\run_dashboard.ps1
```

## Docker

Docker imajı Tesseract içerir ve dashboard ile API'yi ayrı servisler olarak çalıştırır:

```bash
docker compose up --build
```

- Dashboard: <http://localhost:8501>
- API dokümanları: <http://localhost:8000/docs>

Named volume'lar veritabanını, yüklenen dosyaları ve çıktıları kalıcı tutar.

## Streamlit Community Cloud

Depo, tek uygulamalı Community Cloud dağıtımına hazırdır.

1. Bu depoyu GitHub hesabınıza fork edin veya push edin.
2. [Streamlit Community Cloud](https://share.streamlit.io/) sayfasını açın.
3. `rubytaken/InvoiceFlow-AI` deposundan yeni uygulama oluşturun.
4. Branch olarak `main` seçin.
5. Giriş dosyasını `dashboard/streamlit_app.py` yapın.
6. Gelişmiş ayarlarda Python `3.11` seçin.
7. `INVOICEFLOW_API_URL` tanımlamayın.
8. Deploy işlemini başlatın.

Community Cloud, `requirements.txt` dosyasını ve `packages.txt` içindeki Tesseract
paketlerini otomatik kurar. İsteğe bağlı secret'lar uygulama ayarlarına eklenebilir:

```toml
INVOICEFLOW_NVIDIA_API_KEY = "anahtariniz"
INVOICEFLOW_DATABASE_URL = "postgresql+psycopg://kullanici:sifre@sunucu/veritabani"
```

Ücretsiz Community Cloud dosya sistemi geçicidir. Uygulama demo olarak tüm işlevleriyle
çalışır; ancak uygulama yeniden başlatıldığında veya tekrar deploy edildiğinde SQLite
kayıtları ve yüklenen dosyalar sıfırlanabilir. Kalıcı kayıtlar için PostgreSQL kullanın.
Orijinal dosyaların kalıcılığı için ayrıca object storage gerekir ve bu depoya dahil değildir.

Ayrıntılı anlatım: [Cloud dağıtım rehberi](docs/DEPLOYMENT.tr.md)

## API

| Metot | Endpoint | Amaç |
| --- | --- | --- |
| `GET` | `/` | Sağlık ve sürüm bilgisi |
| `POST` | `/api/upload` | Belge yükleme ve işleme |
| `POST` | `/api/upload/batch` | Birden fazla belge işleme |
| `GET` | `/api/documents` | Belge arama ve filtreleme |
| `GET` | `/api/documents/{id}` | Tek belgeyi getirme |
| `PUT` | `/api/documents/{id}` | Düzeltmeleri kaydetme |
| `POST` | `/api/documents/{id}/reprocess` | Belgeyi yeniden işleme |
| `DELETE` | `/api/documents/{id}` | Belgeyi silme |
| `GET` | `/api/analytics/summary` | Dashboard metrikleri |
| `GET` | `/api/analytics/anomalies` | Anomali listesi |
| `GET` | `/api/export/{format}` | JSON, CSV veya Excel çıktısı |

## Kalite Kontrolleri

```bash
python -m ruff check app dashboard scripts tests
python -m pytest -q
```

GitHub Actions, push ve pull request işlemlerinde iki kontrolü de çalıştırır.

## Proje Yapısı

```text
app/                    FastAPI, OCR, çıkarma, doğrulama ve veri katmanı
dashboard/              Streamlit uygulaması, sayfalar, tema ve çeviriler
scripts/                Başlatıcılar, örnek veri ve OCR dil kurulumu
sample_data/            Sentetik demo ve eğitim verileri
tests/                  Unit, entegrasyon, API ve dashboard testleri
.github/                CI, issue/PR şablonları ve Dependabot
```

## Güvenlik ve Katkı

- [Katkı rehberi](CONTRIBUTING.tr.md)
- [Güvenlik politikası](SECURITY.md)
- [MIT lisansı](LICENSE)

Yalnızca sentetik veya kullanma yetkiniz bulunan belgeleri işleyin. Gizli finans belgelerini
herkese açık bir demo uygulamasına yüklemeyin.
