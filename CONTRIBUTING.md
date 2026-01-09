# Contributing to Semantic Dependency Analyzer

Öncelikle projeye katkıda bulunmak istediğiniz için teşekkür ederiz! 🎉

## 🚀 Katkıda Bulunma Süreci

### 1. Repository'yi Fork'layın

- GitHub'da repository sayfasının sağ üst köşesindeki "Fork" butonuna tıklayın

### 2. Fork'u Clone'layın

```bash
git clone https://github.com/YOUR-USERNAME/semantic-analyzer.git
cd semantic-analyzer
```

### 3. Geliştirme Ortamını Kurun

```bash
# Virtual environment oluşturun
python -m venv venv

# Aktif edin
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Bağımlılıkları yükleyin
pip install -r requirements.txt

# Development bağımlılıkları (opsiyonel)
pip install flake8 black pytest
```

### 4. Yeni Branch Oluşturun

```bash
git checkout -b feature/amazing-feature
# veya
git checkout -b fix/bug-fix
```

### 5. Değişikliklerinizi Yapın

- Kod yazın
- Test edin
- Dokümantasyonu güncelleyin (gerekirse)

### 6. Code Style

```bash
# Black formatını uygulayın
black src/

# Flake8 ile kontrol edin
flake8 src/
```

### 7. Commit

```bash
git add .
git commit -m "feat: Add amazing feature"
# veya
git commit -m "fix: Fix critical bug"
```

**Commit Message Konvansiyonu:**

- `feat:` - Yeni özellik
- `fix:` - Bug fix
- `docs:` - Dokümantasyon
- `style:` - Kod formatı
- `refactor:` - Code refactoring
- `test:` - Test ekleme
- `chore:` - Bakım işleri

### 8. Push

```bash
git push origin feature/amazing-feature
```

### 9. Pull Request Oluşturun

- GitHub'da repository'nize gidin
- "Pull Request" butonuna tıklayın
- Değişikliklerinizi açıklayın
- Submit edin

## 📝 Katkı Alanları

### Yeni Modüller

- Yeni analyzer modülleri
- Yeni ecosystem desteği (Cargo, Maven, etc.)
- Runtime sandbox implementasyonu

### İyileştirmeler

- Performans optimizasyonları
- False positive azaltma
- Yeni evasion pattern'leri

### Dokümantasyon

- README iyileştirmeleri
- Tutorial'lar
- API dokümantasyonu

### Bug Fixes

- GitHub Issues'dan bug seçin
- Fix edin ve test edin
- PR gönderin

## 🧪 Testing

```bash
# Import test
python -c "from src.analyzers import SemanticAnalyzer; print('OK')"

# Basic functionality test
python main.py analyze requests
```

## 📋 Checklist (PR öncesi)

- [ ] Kod çalışıyor
- [ ] Dokümantasyon güncellendi
- [ ] Commit mesajları açık
- [ ] Code style uyumlu
- [ ] Tests başarılı

## 💡 Fikirler

Yeni fikirleriniz varsa:

1. GitHub Issues'da yeni issue açın
2. "Feature Request" labeli ekleyin
3. Detaylı açıklama yapın

## 🐛 Bug Report

Bug bulduysanız:

1. GitHub Issues'da yeni issue açın
2. "Bug" labeli ekleyin
3. Şunları ekleyin:
   - Bug açıklaması
   - Reproduce adımları
   - Beklenen davranış
   - Gerçek davranış
   - Environment (OS, Python version)

## 📞 İletişim

- GitHub Issues
- Pull Request discussions

## ⚖️ Lisans

Katkılarınız MIT License altında olacaktır.

---

**Teşekkürler! 🙏**
