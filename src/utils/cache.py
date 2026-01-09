"""
Cache Module
Paket metadata ve indirilen dosyalar için önbellekleme sistemi
"""

import os
import json
import hashlib
import time
from pathlib import Path
from typing import Optional, Any, Dict


class Cache:
    """Disk tabanlı cache sistemi"""
    
    def __init__(self, cache_dir: str = ".cache", ttl: int = 86400):
        """
        Args:
            cache_dir: Cache dizini
            ttl: Time to live (saniye cinsinden, default 24 saat)
        """
        self.cache_dir = Path(cache_dir)
        self.ttl = ttl
        
        # Cache dizinlerini oluştur
        self.metadata_dir = self.cache_dir / "metadata"
        self.packages_dir = self.cache_dir / "packages"
        
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.packages_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_cache_key(self, key: str) -> str:
        """Cache key'i hash'le"""
        return hashlib.md5(key.encode()).hexdigest()
    
    def _get_metadata_path(self, key: str) -> Path:
        """Metadata dosya yolunu döndür"""
        cache_key = self._get_cache_key(key)
        return self.metadata_dir / f"{cache_key}.json"
    
    def _get_package_dir(self, package_name: str, version: str, ecosystem: str) -> Path:
        """Paket dizinini döndür"""
        safe_name = package_name.replace('/', '_').replace('\\', '_')
        return self.packages_dir / ecosystem / safe_name / version
    
    def get_metadata(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Cache'den metadata oku
        
        Args:
            key: Cache key'i
            
        Returns:
            Cached data veya None (bulunamazsa veya süresi dolmuşsa)
        """
        cache_path = self._get_metadata_path(key)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            # TTL kontrolü
            if time.time() - cached_data.get('timestamp', 0) > self.ttl:
                # Süresi dolmuş, sil
                cache_path.unlink()
                return None
            
            return cached_data.get('data')
        
        except (json.JSONDecodeError, IOError):
            return None
    
    def set_metadata(self, key: str, data: Any) -> None:
        """
        Metadata'yı cache'e yaz
        
        Args:
            key: Cache key'i
            data: Cache'lenecek data
        """
        cache_path = self._get_metadata_path(key)
        
        cached_data = {
            'timestamp': time.time(),
            'data': data
        }
        
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cached_data, f, indent=2)
        except IOError as e:
            # Cache yazma hatası - sessizce devam et
            pass
    
    def get_package_path(self, package_name: str, version: str, ecosystem: str) -> Optional[Path]:
        """
        İndirilen paketin yolunu döndür
        
        Args:
            package_name: Paket adı
            version: Versiyon
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            Paket dizini varsa Path, yoksa None
        """
        package_dir = self._get_package_dir(package_name, version, ecosystem)
        
        if package_dir.exists():
            return package_dir
        
        return None
    
    def save_package(self, package_name: str, version: str, ecosystem: str) -> Path:
        """
        Paket için dizin oluştur ve yolunu döndür
        
        Args:
            package_name: Paket adı
            version: Versiyon
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            Paket dizini path'i
        """
        package_dir = self._get_package_dir(package_name, version, ecosystem)
        package_dir.mkdir(parents=True, exist_ok=True)
        return package_dir
    
    def clear_metadata(self) -> None:
        """Tüm metadata cache'ini temizle"""
        for cache_file in self.metadata_dir.glob("*.json"):
            try:
                cache_file.unlink()
            except OSError:
                pass
    
    def clear_packages(self) -> None:
        """Tüm indirilen paketleri temizle"""
        import shutil
        try:
            shutil.rmtree(self.packages_dir)
            self.packages_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
    
    def clear_all(self) -> None:
        """Tüm cache'i temizle"""
        self.clear_metadata()
        self.clear_packages()
    
    def get_size(self) -> Dict[str, int]:
        """
        Cache boyutunu hesapla
        
        Returns:
            Dict with 'metadata' and 'packages' sizes in bytes
        """
        def dir_size(path: Path) -> int:
            total = 0
            for item in path.rglob('*'):
                if item.is_file():
                    total += item.stat().st_size
            return total
        
        return {
            'metadata': dir_size(self.metadata_dir),
            'packages': dir_size(self.packages_dir),
            'total': dir_size(self.cache_dir)
        }
