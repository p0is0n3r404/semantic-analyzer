# 🎯 Semantic Dependency Analyzer - Komut Referansı

## Sanal Ortam Komutları

### Aktivasyon

```batch
# Windows
activate.bat
# veya manuel
venv\Scripts\activate

# Linux/Mac
./activate.sh
# veya manuel
source venv/bin/activate
```

### Deaktivasyon

```batch
deactivate
```

## Ana Komutlar

### 1. analyze - Tek Paket Analizi

```bash
python main.py analyze <package> [options]

# Temel kullanım
python main.py analyze requests

# Spesifik versiyon
python main.py analyze requests --version 2.31.0

# NPM paketi
python main.py analyze express --ecosystem npm

# Rapor kaydet
python main.py analyze flask --output flask_report.json

# AI ile analiz (opsiyonel)
python main.py analyze django --ai --api-key sk-YOUR-KEY
```

**Options:**

- `--version, -v`: Paket versiyonu (opsiyonel)
- `--ecosystem, -e`: `pypi` veya `npm` (default: pypi)
- `--output, -o`: JSON çıktı dosyası
- `--ai`: AI analizi aktif et
- `--api-key`: LLM API anahtarı

### 2. compare - Versiyon Karşılaştırma

```bash
python main.py compare <package> <old_version> <new_version> [options]

# Temel kullanım
python main.py compare requests 2.28.0 2.31.0

# NPM ile
python main.py compare express 4.17.0 4.18.0 --ecosystem npm

# Rapor kaydet
python main.py compare django 4.2.0 5.0.0 --output diff_report.json

# AI diff analizi
python main.py compare flask 2.0.0 3.0.0 --ai --api-key YOUR-KEY
```

**Options:**

- `--ecosystem, -e`: `pypi` veya `npm` (default: pypi)
- `--output, -o`: JSON çıktı dosyası
- `--ai`: AI diff analizi

### 3. deep-scan - Derin Bağımlılık Taraması

```bash
python main.py deep-scan <package> [options]

# Temel kullanım (depth: 5)
python main.py deep-scan flask

# Özel depth
python main.py deep-scan django --max-depth 10

# Spesifik versiyon
python main.py deep-scan requests --version 2.31.0 --max-depth 5

# NPM paketi
python main.py deep-scan express --ecosystem npm --max-depth 8

# Rapor kaydet
python main.py deep-scan flask --max-depth 5 --output deps.json
```

**Options:**

- `--version, -v`: Paket versiyonu
- `--ecosystem, -e`: `pypi` veya `npm`
- `--max-depth`: Maksimum bağımlılık derinliği (default: 5)
- `--output, -o`: JSON çıktı dosyası

### 4. evasion-check - Evasion Tekniği Tespiti

```bash
python main.py evasion-check <path> [options]

# Dizin analizi
python main.py evasion-check ./suspicious-package

# Rapor kaydet
python main.py evasion-check ./package --output evasion_report.json
```

**Options:**

- `--output, -o`: JSON çıktı dosyası

## Yardımcı Komutlar

### Help

```bash
# Genel yardım
python main.py --help

# Komut spesifik yardım
python main.py analyze --help
python main.py compare --help
python main.py deep-scan --help
python main.py evasion-check --help
```

### Versiyon

```bash
python --version
pip list  # Yüklü paketleri göster
```

## Cache Yönetimi

### Cache Boyutu Kontrol

```python
python -c "from src.utils.cache import Cache; c=Cache(); import json; print(json.dumps(c.get_size(), indent=2))"
```

### Cache Temizleme

```python
# Tüm cache'i temizle
python -c "from src.utils.cache import Cache; Cache().clear_all(); print('Cache cleared!')"

# Sadece metadata
python -c "from src.utils.cache import Cache; Cache().clear_metadata(); print('Metadata cleared!')"

# Sadece paketler
python -c "from src.utils.cache import Cache; Cache().clear_packages(); print('Packages cleared!')"
```

## Log Yönetimi

### Log Görüntüleme

```bash
# Windows
type semantic_analyzer.log
notepad semantic_analyzer.log

# Linux/Mac
cat semantic_analyzer.log
tail -f semantic_analyzer.log  # Real-time
less semantic_analyzer.log
```

### Log Temizleme

```bash
# Windows
del semantic_analyzer.log

# Linux/Mac
rm semantic_analyzer.log
```

## Paket Yönetimi

### Bağımlılıkları Güncelle

```bash
pip install --upgrade -r requirements.txt
```

### Tek Paket Güncelle

```bash
pip install --upgrade requests
```

### Yüklü Paketleri Listele

```bash
pip list
pip freeze
```

## Programatik Kullanım

### Python Script'ten Kullanım

```python
from src.analyzers import SemanticAnalyzer

# Analyzer oluştur
analyzer = SemanticAnalyzer(ecosystem='pypi')

# Paket analiz et
report = analyzer.analyze_package('requests', version='2.31.0')

# Sonuçları kontrol et
if report['final_verdict']['risk_level'] == 'CRITICAL':
    print("⚠️ DANGEROUS PACKAGE!")
else:
    print("✅ Safe to use")

# Rapor kaydet
analyzer.save_report(report, 'report.json')
```

### Diff Analizi

```python
from src.analyzers import SemanticAnalyzer

analyzer = SemanticAnalyzer(ecosystem='pypi')
diff_report = analyzer.compare_versions('django', '4.2.0', '5.0.0')

print(f"Risk Score: {diff_report['behavioral_score']['total_score']}/100")
```

### Evasion Detection

```python
from src.analyzers import EvasionDetector
from pathlib import Path

detector = EvasionDetector()
report = detector.analyze_directory(Path('./package'))

print(f"Detected techniques: {report['summary']['total_techniques']}")
```

### Transitive Scan

```python
from src.analyzers import TransitiveDependencyScanner

scanner = TransitiveDependencyScanner(max_depth=5)
report = scanner.scan_full_dependency_tree('flask', '3.0.0', 'pypi')

print(f"Total packages: {report['summary']['total_packages']}")
print(f"High risk: {report['summary']['high_risk_count']}")
```

## Örnek Workflow'lar

### Workflow 1: Yeni Paket Değerlendirmesi

```bash
# 1. Basit analiz
python main.py analyze new-package

# 2. Eğer kritik değilse, bağımlılıkları tara
python main.py deep-scan new-package --max-depth 5

# 3. Şüpheli bulgu varsa, evasion kontrol
python main.py evasion-check .cache/packages/pypi/new-package/latest
```

### Workflow 2: Güncelleme Değerlendirmesi

```bash
# 1. Versiyon karşılaştır
python main.py compare package 1.0.0 2.0.0

# 2. Yeni versiyon analizi
python main.py analyze package --version 2.0.0

# 3. Rapor kaydet
python main.py compare package 1.0.0 2.0.0 --output update_check.json
```

### Workflow 3: Supply Chain Audit

```bash
# 1. Ana paket + tüm bağımlılıklar
python main.py deep-scan main-app --max-depth 10 --output audit.json

# 2. High-risk paketleri analiz et
# (JSON'dan çıkar ve tek tek analiz et)

# 3. Final rapor
```

## JSON Rapor Analizi

### jq ile Filtreleme (Linux/Mac)

```bash
# Sadece kritik bulguları göster
cat report.json | jq '.behavioral_score | select(.total_score > 60)'

# Tehlikeli çağrıları listele
cat report.json | jq '.ast_analysis.dangerous_calls[]'

# Risk summary
cat report.json | jq '.final_verdict'
```

### Python ile Filtreleme

```python
import json

with open('report.json') as f:
    data = json.load(f)

# Kritik findings
score = data['behavioral_score']['total_score']
if score >= 60:
    print("⚠️ HIGH RISK PACKAGE")

# Tehlikeli çağrılar
for call in data['ast_analysis']['dangerous_calls']:
    print(f"- {call['function_name']} at {call['file_path']}:{call['line_number']}")
```

## Troubleshooting

### ModuleNotFoundError

```bash
# Sanal ortamın aktif olduğunu kontrol et
which python  # Linux/Mac
where python  # Windows

# Should show: .../semantic-analyzer/venv/...
```

### Import Errors

```bash
# Bağımlılıkları yeniden yükle
pip install -r requirements.txt --force-reinstall
```

### Slow Performance

```bash
# Cache'i temizle
python -c "from src.utils.cache import Cache; Cache().clear_all()"

# Max depth'i azalt
python main.py deep-scan package --max-depth 3
```

### Out of Memory

```bash
# Daha az dosya analiz et
# veya
# Max depth'i azalt
python main.py deep-scan package --max-depth 2
```

## Kısayollar (Alias'lar)

### Windows (PowerShell Profile)

```powershell
# $PROFILE dosyasına ekle
function Analyze-Package { python main.py analyze $args }
function Compare-Versions { python main.py compare $args }
function Deep-Scan { python main.py deep-scan $args }

# Kullanım:
Analyze-Package requests
Compare-Versions django 4.2.0 5.0.0
```

### Linux/Mac (.bashrc veya .zshrc)

```bash
# Ekle:
alias sa-analyze='python main.py analyze'
alias sa-compare='python main.py compare'
alias sa-scan='python main.py deep-scan'
alias sa-evasion='python main.py evasion-check'

# Kullanım:
sa-analyze requests
sa-compare django 4.2.0 5.0.0
```

---

**Hızlı Referans İçin Bu Dosyayı Kaydedin! 📋**
