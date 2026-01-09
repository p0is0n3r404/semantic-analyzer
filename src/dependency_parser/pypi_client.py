"""
PyPI Client
PyPI paketlerini indiren ve metadata'sını parse eden modül
"""

import requests
import tarfile
import zipfile
import io
from pathlib import Path
from typing import Dict, List, Optional, Any
from packaging import version as pkg_version
from ..utils.logger import logger
from ..utils.cache import Cache


class PyPIClient:
    """PyPI paketleri için client"""
    
    PYPI_API_URL = "https://pypi.org/pypi/{package}/json"
    PYPI_VERSION_URL = "https://pypi.org/pypi/{package}/{version}/json"
    
    def __init__(self, cache: Optional[Cache] = None):
        """
        Args:
            cache: Cache instance (opsiyonel)
        """
        self.cache = cache or Cache()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SemanticAnalyzer/0.1.0'
        })
    
    def get_package_info(self, package_name: str, version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        PyPI'dan paket bilgilerini al
        
        Args:
            package_name: Paket adı
            version: Spesifik versiyon (opsiyonel, latest alınır)
            
        Returns:
            Paket metadata dictionary veya None
        """
        cache_key = f"pypi:{package_name}:{version or 'latest'}"
        
        # Cache'de varsa döndür
        cached = self.cache.get_metadata(cache_key)
        if cached:
            logger.debug(f"Cache hit: {package_name} {version or 'latest'}")
            return cached
        
        # API'dan çek
        try:
            if version:
                url = self.PYPI_VERSION_URL.format(package=package_name, version=version)
            else:
                url = self.PYPI_API_URL.format(package=package_name)
            
            logger.debug(f"Fetching metadata: {package_name} {version or 'latest'}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Cache'e kaydet
            self.cache.set_metadata(cache_key, data)
            
            return data
        
        except requests.RequestException as e:
            logger.error(f"Failed to fetch {package_name}: {e}")
            return None
    
    def get_latest_version(self, package_name: str) -> Optional[str]:
        """
        Paketin en son versiyonunu al
        
        Args:
            package_name: Paket adı
            
        Returns:
            Versiyon string veya None
        """
        info = self.get_package_info(package_name)
        if info and 'info' in info:
            return info['info'].get('version')
        return None
    
    def get_all_versions(self, package_name: str) -> List[str]:
        """
        Paketin tüm versiyonlarını listele
        
        Args:
            package_name: Paket adı
            
        Returns:
            Versiyon listesi (yeniden eskiye sıralı)
        """
        info = self.get_package_info(package_name)
        if not info or 'releases' not in info:
            return []
        
        versions = list(info['releases'].keys())
        
        # Versiyonları sırala
        try:
            sorted_versions = sorted(
                versions,
                key=lambda v: pkg_version.parse(v),
                reverse=True
            )
            return sorted_versions
        except Exception:
            return versions
    
    def download_package(self, package_name: str, version: Optional[str] = None, 
                        output_dir: Optional[Path] = None) -> Optional[Path]:
        """
        Paketi indir ve extract et
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            output_dir: Çıktı dizini (opsiyonel, cache kullanılır)
            
        Returns:
            Extract edilen dizinin path'i veya None
        """
        # Versiyon belirtilmemişse latest al
        if not version:
            version = self.get_latest_version(package_name)
            if not version:
                logger.error(f"Could not determine latest version for {package_name}")
                return None
        
        # Cache'de var mı kontrol et
        cached_path = self.cache.get_package_path(package_name, version, 'pypi')
        if cached_path and cached_path.exists():
            logger.info(f"Package already cached: {package_name} {version}")
            return cached_path
        
        # Paket bilgilerini al
        info = self.get_package_info(package_name, version)
        if not info:
            return None
        
        # İndirme URL'ini bul (source distribution tercih et)
        download_url = self._get_download_url(info, version)
        if not download_url:
            logger.error(f"No download URL found for {package_name} {version}")
            return None
        
        # İndir
        logger.info(f"Downloading {package_name} {version}...")
        try:
            response = self.session.get(download_url, timeout=30, stream=True)
            response.raise_for_status()
            
            # Dosya içeriğini memory'de tut
            file_content = io.BytesIO(response.content)
            
            # Extract dizinini belirle
            if output_dir:
                extract_dir = Path(output_dir) / package_name / version
            else:
                extract_dir = self.cache.save_package(package_name, version, 'pypi')
            
            extract_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract et
            if download_url.endswith('.tar.gz') or download_url.endswith('.tgz'):
                with tarfile.open(fileobj=file_content, mode='r:gz') as tar:
                    tar.extractall(path=extract_dir)
            elif download_url.endswith('.zip') or download_url.endswith('.whl'):
                with zipfile.ZipFile(file_content) as zip_file:
                    zip_file.extractall(path=extract_dir)
            else:
                logger.error(f"Unsupported archive format: {download_url}")
                return None
            
            logger.success(f"Downloaded and extracted: {package_name} {version}")
            return extract_dir
        
        except requests.RequestException as e:
            logger.error(f"Download failed for {package_name}: {e}")
            return None
        except (tarfile.TarError, zipfile.BadZipFile) as e:
            logger.error(f"Extraction failed for {package_name}: {e}")
            return None
    
    def _get_download_url(self, package_info: Dict[str, Any], version: str) -> Optional[str]:
        """
        Paket için download URL'ini bul
        
        Öncelik sırası:
        1. Source distribution (.tar.gz)
        2. Wheel (.whl)
        3. Zip archive
        
        Args:
            package_info: PyPI paket metadata
            version: Versiyon
            
        Returns:
            Download URL veya None
        """
        if 'urls' in package_info:
            urls = package_info['urls']
        elif 'releases' in package_info and version in package_info['releases']:
            urls = package_info['releases'][version]
        else:
            return None
        
        # Source distribution ara
        for url_info in urls:
            if url_info.get('packagetype') == 'sdist':
                return url_info.get('url')
        
        # Wheel ara
        for url_info in urls:
            if url_info.get('packagetype') == 'bdist_wheel':
                return url_info.get('url')
        
        # Herhangi bir arşiv
        for url_info in urls:
            return url_info.get('url')
        
        return None
    
    def parse_dependencies(self, package_name: str, version: Optional[str] = None) -> Dict[str, List[str]]:
        """
        Paketin bağımlılıklarını parse et
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            
        Returns:
            Dict with 'runtime' and 'dev' dependencies
        """
        info = self.get_package_info(package_name, version)
        if not info or 'info' not in info:
            return {'runtime': [], 'dev': []}
        
        pkg_info = info['info']
        
        # requires_dist alanından bağımlılıkları al
        requires_dist = pkg_info.get('requires_dist', []) or []
        
        runtime_deps = []
        dev_deps = []
        
        for req in requires_dist:
            # Extra marker'ları kontrol et (dev, test, etc.)
            if 'extra ==' in req:
                dep_name = self._extract_package_name(req.split(';')[0].strip())
                if dep_name:
                    dev_deps.append(dep_name)
            else:
                dep_name = self._extract_package_name(req.split(';')[0].strip())
                if dep_name:
                    runtime_deps.append(dep_name)
        
        return {
            'runtime': runtime_deps,
            'dev': dev_deps
        }
    
    def _extract_package_name(self, requirement_string: str) -> Optional[str]:
        """
        Requirement string'inden sadece paket adını çıkar
        
        Örnekler:
            'requests>=2.28.0' -> 'requests'
            'urllib3<3,>=1.21.1' -> 'urllib3'
            'certifi>=2017.4.17' -> 'certifi'
        
        Args:
            requirement_string: Requirement string (e.g., 'package>=1.0.0')
            
        Returns:
            Paket adı veya None
        """
        import re
        
        # Version constraint karakterlerini bul ve ondan önce kes
        # Constraint karakterleri: <, >, =, !, ~, ^, [, space
        match = re.match(r'^([a-zA-Z0-9\-_.]+)', requirement_string)
        if match:
            return match.group(1)
        
        return None

