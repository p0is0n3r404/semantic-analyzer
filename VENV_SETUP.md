# Sanal Ortam Kurulum Rehberi

## ✅ Kurulum Tamamlandı!

Semantic Dependency Analyzer artık izole bir Python sanal ortamı içinde çalışıyor.

## 🚀 Hızlı Başlangıç

### Windows:

```batch
# Sanal ortamı aktif et
activate.bat

# Veya manuel:
venv\Scripts\activate
```

### Linux/Mac:

```bash
# Çalıştırılabilir yap (ilk seferinde)
chmod +x activate.sh

# Sanal ortamı aktif et
./activate.sh

# Veya manuel:
source venv/bin/activate
```

## 📦 Yüklü Paketler

Sanal ortamda şu paketler yüklü:

- ✅ requests (2.32.5)
- ✅ packaging (25.0)
- ✅ beautifulsoup4 (4.14.3)
- ✅ colorama (0.4.6)
- ✅ tqdm (4.67.1)
- ✅ py7zr (0.20.8)
- ✅ jsonschema (4.24.3)

## 🎯 Kullanım Örnekleri

### 1. Basit Paket Analizi

```bash
python main.py analyze requests --ecosystem pypi
```

### 2. NPM Paketi Analizi

```bash
python main.py analyze express --ecosystem npm
```

### 3. Versiyon Karşılaştırma

```bash
python main.py compare django 4.2.0 5.0.0 --ecosystem pypi
```

### 4. Derin Bağımlılık Taraması

```bash
python main.py deep-scan flask --max-depth 5 --output report.json
```

### 5. Evasion Tekniği Tespiti

```bash
python main.py evasion-check ./suspicious-package
```

## 💾 Rapor Kaydetme

Analiz sonuçlarını JSON olarak kaydet:

```bash
python main.py analyze numpy --output numpy_analysis.json
```

## 🔧 Sanal Ortamdan Çıkış

```bash
deactivate
```

## 🔄 Paketleri Güncelleme

Sanal ortam aktifken:

```bash
pip install --upgrade -r requirements.txt
```

## 📊 Performans İpuçları

### Cache Temizleme

```bash
# Cache'i görmek için
python -c "from src.utils.cache import Cache; c=Cache(); print(c.get_size())"

# Temizlemek için
python -c "from src.utils.cache import Cache; Cache().clear_all()"
```

### Log Dosyası

Analizler `semantic_analyzer.log` dosyasına kaydedilir:

```bash
type semantic_analyzer.log  # Windows
cat semantic_analyzer.log   # Linux/Mac
```

## 🛡️ Güvenlik Özellikleri

### 1. Tehlikeli Fonksiyon Tespiti

- eval(), exec()
- os.system(), subprocess
- socket operations
- Filesystem access

### 2. Evasion Tespiti

- Polimorfik kodlama
- Time bombs
- Anti-debugging
- Code obfuscation

### 3. False Positive Filtreleme

- README analizi
- Dokümantasyon kontrolü
- Context-aware filtreleme

### 4. Derin Bağımlılık Analizi

- Transitive dependencies
- Risk skorlama
- Depth distribution

## 📈 Risk Seviyeleri

| Skor   | Risk Seviyesi | Örnek                          |
| ------ | ------------- | ------------------------------ |
| 80-100 | 🚨 CRITICAL   | eval() + obfuscation + network |
| 60-79  | ⛔ HIGH       | subprocess + sensitive files   |
| 40-59  | ⚠️ MEDIUM     | Network access + crypto        |
| 20-39  | ⚡ LOW        | Minor concerns                 |
| 0-19   | ✅ SAFE       | No issues                      |

## 🎓 Gelişmiş Özellikler

### AI Analizi (Opsiyonel)

OpenAI API key ile:

```bash
python main.py analyze suspicious-pkg --ai --api-key sk-YOUR-KEY
```

### Özel Depth Limiti

```bash
python main.py deep-scan package --max-depth 10
```

### Sadece Kritik Bulguları Göster

Output JSON'ı filtrele:

```bash
python main.py analyze pkg --output report.json
# Sonra jq ile filtrele (Linux/Mac)
cat report.json | jq '.behavioral_score | select(.total_score > 60)'
```

## 🐛 Sorun Giderme

### Import Hataları

```bash
# Sanal ortamın aktif olduğundan emin ol
which python  # Linux/Mac
where python  # Windows

# Bağımlılıkları yeniden yükle
pip install -r requirements.txt --force-reinstall
```

### ModuleNotFoundError

```bash
# Python path'i kontrol et
python -c "import sys; print('\n'.join(sys.path))"

# Src modülünü manuel ekle (gerekirse)
export PYTHONPATH="${PYTHONPATH}:$(pwd)"  # Linux/Mac
set PYTHONPATH=%PYTHONPATH%;%CD%          # Windows
```

### Cache Problemleri

```bash
# Cache'i temizle ve tekrar dene
python -c "from src.utils.cache import Cache; Cache('.cache').clear_all()"
```

## 📞 Yardım

Yardım menüsü:

```bash
python main.py --help
python main.py analyze --help
python main.py compare --help
python main.py deep-scan --help
python main.py evasion-check --help
```

## 🎉 Test Et!

Hızlı test:

```bash
# Güvenli bir paket
python main.py analyze requests --ecosystem pypi

# Beklenen çıktı:
# Risk Score: 0-30/100
# Risk Level: SAFE/LOW
# Verdict: ✅ SAFE
```

---

**Artık kullanıma hazırsınız! 🚀**

Sanal ortam sayesinde:

- ✅ İzole çalışma ortamı
- ✅ Sistem Python'una karışmaz
- ✅ Bağımlılıklar ayrı
- ✅ Temiz kurulum/kaldırma
