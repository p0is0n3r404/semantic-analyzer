"""
NPM Client
NPM paketlerini indiren ve metadata'sını parse eden modül
"""

import requests
import tarfile
import json
import io
from pathlib import Path
from typing import Dict, List, Optional, Any
from ..utils.logger import logger
from ..utils.cache import Cache


class NPMClient:
    """NPM paketleri için client"""
    
    NPM_REGISTRY_URL = "https://registry.npmjs.org/{package}"
    NPM_VERSION_URL = "https://registry.npmjs.org/{package}/{version}"
    
    def __init__(self, cache: Optional[Cache] = None):
        """
        Args:
            cache: Cache instance (opsiyonel)
        """
        self.cache = cache or Cache()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SemanticAnalyzer/0.1.0',
            'Accept': 'application/json'
        })
    
    def get_package_metadata(self, package_name: str, version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        NPM registry'den paket metadata'sını al
        
        Args:
            package_name: Paket adı (@scope/package formatında olabilir)
            version: Spesifik versiyon (opsiyonel)
            
        Returns:
            Paket metadata dictionary veya None
        """
        cache_key = f"npm:{package_name}:{version or 'latest'}"
        
        # Cache'de varsa döndür
        cached = self.cache.get_metadata(cache_key)
        if cached:
            logger.debug(f"Cache hit: {package_name} {version or 'latest'}")
            return cached
        
        # API'dan çek
        try:
            url = self.NPM_REGISTRY_URL.format(package=package_name)
            
            logger.debug(f"Fetching metadata: {package_name} {version or 'latest'}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            # Spesifik versiyon istenmişse filtrele
            if version and version != 'latest':
                if 'versions' in data and version in data['versions']:
                    data = data['versions'][version]
                else:
                    logger.error(f"Version {version} not found for {package_name}")
                    return None
            elif version == 'latest':
                # Latest version'ı al
                latest_ver = data.get('dist-tags', {}).get('latest')
                if latest_ver and 'versions' in data:
                    data = data['versions'][latest_ver]
            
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
        metadata = self.get_package_metadata(package_name)
        if metadata:
            # Eğer tam metadata geldiyse dist-tags'den al
            if 'dist-tags' in metadata:
                return metadata['dist-tags'].get('latest')
            # Eğer spesifik versiyon geldiyse version field'ını al
            elif 'version' in metadata:
                return metadata['version']
        return None
    
    def get_all_versions(self, package_name: str) -> List[str]:
        """
        Paketin tüm versiyonlarını listele
        
        Args:
            package_name: Paket adı
            
        Returns:
            Versiyon listesi
        """
        try:
            url = self.NPM_REGISTRY_URL.format(package=package_name)
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if 'versions' in data:
                return list(data['versions'].keys())
            
            return []
        
        except requests.RequestException:
            return []
    
    def download_package(self, package_name: str, version: Optional[str] = None,
                        output_dir: Optional[Path] = None) -> Optional[Path]:
        """
        NPM paketini indir ve extract et
        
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
        cached_path = self.cache.get_package_path(package_name, version, 'npm')
        if cached_path and cached_path.exists():
            logger.info(f"Package already cached: {package_name} {version}")
            return cached_path
        
        # Paket metadata'sını al
        metadata = self.get_package_metadata(package_name, version)
        if not metadata:
            return None
        
        # Tarball URL'ini al
        tarball_url = self._get_tarball_url(metadata)
        if not tarball_url:
            logger.error(f"No tarball URL found for {package_name} {version}")
            return None
        
        # İndir
        logger.info(f"Downloading {package_name}@{version}...")
        try:
            response = self.session.get(tarball_url, timeout=30, stream=True)
            response.raise_for_status()
            
            # Dosya içeriğini memory'de tut
            file_content = io.BytesIO(response.content)
            
            # Extract dizinini belirle
            if output_dir:
                extract_dir = Path(output_dir) / package_name / version
            else:
                extract_dir = self.cache.save_package(package_name, version, 'npm')
            
            extract_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract et (NPM tarball'ları gzip'li tar)
            with tarfile.open(fileobj=file_content, mode='r:gz') as tar:
                tar.extractall(path=extract_dir)
            
            logger.success(f"Downloaded and extracted: {package_name}@{version}")
            return extract_dir
        
        except requests.RequestException as e:
            logger.error(f"Download failed for {package_name}: {e}")
            return None
        except tarfile.TarError as e:
            logger.error(f"Extraction failed for {package_name}: {e}")
            return None
    
    def _get_tarball_url(self, metadata: Dict[str, Any]) -> Optional[str]:
        """
        Metadata'dan tarball URL'ini çıkar
        
        Args:
            metadata: NPM paket metadata
            
        Returns:
            Tarball URL veya None
        """
        # dist.tarball alanı genellikle tarball URL'ini içerir
        if 'dist' in metadata and 'tarball' in metadata['dist']:
            return metadata['dist']['tarball']
        
        # Alternatif: _attachments
        if '_attachments' in metadata:
            for attachment in metadata['_attachments'].values():
                return attachment.get('url')
        
        return None
    
    def parse_package_json(self, package_dir: Path) -> Optional[Dict[str, Any]]:
        """
        package.json dosyasını parse et
        
        Args:
            package_dir: Paket dizini
            
        Returns:
            package.json içeriği veya None
        """
        # NPM tarball'ları genellikle package/ altında extract edilir
        possible_paths = [
            package_dir / 'package' / 'package.json',
            package_dir / 'package.json',
        ]
        
        for pkg_json_path in possible_paths:
            if pkg_json_path.exists():
                try:
                    with open(pkg_json_path, 'r', encoding='utf-8') as f:
                        return json.load(f)
                except (json.JSONDecodeError, IOError) as e:
                    logger.error(f"Failed to parse package.json: {e}")
                    continue
        
        logger.warning(f"package.json not found in {package_dir}")
        return None
    
    def parse_dependencies(self, package_name: str, version: Optional[str] = None) -> Dict[str, List[str]]:
        """
        Paketin bağımlılıklarını parse et
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            
        Returns:
            Dict with 'runtime', 'dev', 'peer', and 'optional' dependencies
        """
        metadata = self.get_package_metadata(package_name, version)
        if not metadata:
            return {'runtime': [], 'dev': [], 'peer': [], 'optional': []}
        
        return {
            'runtime': list(metadata.get('dependencies', {}).keys()),
            'dev': list(metadata.get('devDependencies', {}).keys()),
            'peer': list(metadata.get('peerDependencies', {}).keys()),
            'optional': list(metadata.get('optionalDependencies', {}).keys()),
        }
    
    def resolve_dependencies(self, package_name: str, version: Optional[str] = None,
                           include_dev: bool = False) -> List[str]:
        """
        Paketin tüm bağımlılıklarını çözümle
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            include_dev: Dev dependencies dahil edilsin mi
            
        Returns:
            Bağımlılık listesi (paket@versiyon formatında)
        """
        deps = self.parse_dependencies(package_name, version)
        
        all_deps = deps['runtime'][:]
        
        if include_dev:
            all_deps.extend(deps['dev'])
        
        # Peer ve optional dependencies'i de ekle
        all_deps.extend(deps['peer'])
        all_deps.extend(deps['optional'])
        
        return list(set(all_deps))  # Deduplicate
