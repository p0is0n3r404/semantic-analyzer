"""
Dependency Parser
PyPI ve NPM bağımlılıklarını parse eden ana modül
"""

from pathlib import Path
from typing import Dict, List, Set, Optional, Any, Tuple
from .pypi_client import PyPIClient
from .npm_client import NPMClient
from .extractor import Extractor
from ..utils.logger import logger
from ..utils.cache import Cache


class DependencyNode:
    """Bağımlılık ağacında bir node"""
    
    def __init__(self, name: str, version: str, ecosystem: str, depth: int = 0):
        self.name = name
        self.version = version
        self.ecosystem = ecosystem
        self.depth = depth
        self.dependencies: List['DependencyNode'] = []
        self.path: Optional[Path] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Node'u dictionary'e çevir"""
        return {
            'name': self.name,
            'version': self.version,
            'ecosystem': self.ecosystem,
            'depth': self.depth,
            'path': str(self.path) if self.path else None,
            'dependencies': [dep.to_dict() for dep in self.dependencies]
        }
    
    def __repr__(self) -> str:
        indent = "  " * self.depth
        return f"{indent}{self.name}@{self.version} ({self.ecosystem})"


class DependencyParser:
    """Ana bağımlılık parser sınıfı"""
    
    def __init__(self, cache_dir: str = ".cache", max_depth: int = 3):
        """
        Args:
            cache_dir: Cache dizini
            max_depth: Maksimum bağımlılık derinliği (circular dependency önleme)
        """
        self.cache = Cache(cache_dir)
        self.max_depth = max_depth
        
        # Client'ları initialize et
        self.pypi_client = PyPIClient(self.cache)
        self.npm_client = NPMClient(self.cache)
        self.extractor = Extractor()
        
        # Circular dependency takibi
        self._visited: Set[Tuple[str, str]] = set()
    
    def parse_package(self, package_name: str, version: Optional[str] = None, 
                     ecosystem: str = 'pypi') -> Optional[DependencyNode]:
        """
        Paketi parse et ve dependency node döndür
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            DependencyNode veya None
        """
        logger.section(f"Parsing {ecosystem.upper()} Package")
        logger.info(f"Package: {package_name}")
        
        if ecosystem == 'pypi':
            return self._parse_pypi_package(package_name, version)
        elif ecosystem == 'npm':
            return self._parse_npm_package(package_name, version)
        else:
            logger.error(f"Unsupported ecosystem: {ecosystem}")
            return None
    
    def _parse_pypi_package(self, package_name: str, version: Optional[str] = None, 
                           depth: int = 0) -> Optional[DependencyNode]:
        """PyPI paketini parse et"""
        # Circular dependency kontrolü
        pkg_key = (package_name, version or 'latest')
        if pkg_key in self._visited:
            logger.warning(f"Circular dependency detected: {package_name}")
            return None
        
        # Max depth kontrolü
        if depth > self.max_depth:
            logger.warning(f"Max depth reached for {package_name}")
            return None
        
        self._visited.add(pkg_key)
        
        # Versiyon çözümle
        if not version:
            version = self.pypi_client.get_latest_version(package_name)
            if not version:
                logger.error(f"Could not resolve version for {package_name}")
                return None
        
        logger.info(f"{'  ' * depth}├─ {package_name} {version}")
        
        # Node oluştur
        node = DependencyNode(package_name, version, 'pypi', depth)
        
        # Paketi indir
        package_path = self.pypi_client.download_package(package_name, version)
        if package_path:
            node.path = package_path
        
        # Bağımlılıkları al (sadece max_depth'e kadar)
        if depth < self.max_depth:
            deps = self.pypi_client.parse_dependencies(package_name, version)
            
            for dep_string in deps['runtime'][:10]:  # İlk 10 bağımlılık (performans için)
                # Dependency string'ini parse et (örn: "requests>=2.0.0")
                dep_name = self._extract_package_name(dep_string)
                
                if dep_name:
                    dep_node = self._parse_pypi_package(dep_name, None, depth + 1)
                    if dep_node:
                        node.dependencies.append(dep_node)
        
        return node
    
    def _parse_npm_package(self, package_name: str, version: Optional[str] = None,
                          depth: int = 0) -> Optional[DependencyNode]:
        """NPM paketini parse et"""
        # Circular dependency kontrolü
        pkg_key = (package_name, version or 'latest')
        if pkg_key in self._visited:
            logger.warning(f"Circular dependency detected: {package_name}")
            return None
        
        # Max depth kontrolü
        if depth > self.max_depth:
            logger.warning(f"Max depth reached for {package_name}")
            return None
        
        self._visited.add(pkg_key)
        
        # Versiyon çözümle
        if not version:
            version = self.npm_client.get_latest_version(package_name)
            if not version:
                logger.error(f"Could not resolve version for {package_name}")
                return None
        
        logger.info(f"{'  ' * depth}├─ {package_name}@{version}")
        
        # Node oluştur
        node = DependencyNode(package_name, version, 'npm', depth)
        
        # Paketi indir
        package_path = self.npm_client.download_package(package_name, version)
        if package_path:
            node.path = package_path
        
        # Bağımlılıkları al (sadece max_depth'e kadar)
        if depth < self.max_depth:
            deps = self.npm_client.parse_dependencies(package_name, version)
            
            # Runtime dependencies (ilk 10)
            for dep_name in deps['runtime'][:10]:
                dep_node = self._parse_npm_package(dep_name, None, depth + 1)
                if dep_node:
                    node.dependencies.append(dep_node)
        
        return node
    
    def _extract_package_name(self, dep_string: str) -> Optional[str]:
        """
        Dependency string'inden paket adını çıkar
        Örn: "requests>=2.0.0" -> "requests"
        """
        # Operatörleri temizle
        for op in ['>=', '<=', '==', '!=', '~=', '>', '<', '[']:
            if op in dep_string:
                dep_string = dep_string.split(op)[0]
                break
        
        return dep_string.strip() if dep_string.strip() else None
    
    def build_dependency_tree(self, package_name: str, version: Optional[str] = None,
                            ecosystem: str = 'pypi') -> Optional[DependencyNode]:
        """
        Bağımlılık ağacını oluştur
        
        Args:
            package_name: Root paket adı
            version: Versiyon
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            Root DependencyNode
        """
        # Visited set'i sıfırla
        self._visited.clear()
        
        # Parse et
        root_node = self.parse_package(package_name, version, ecosystem)
        
        if root_node:
            logger.success(f"Dependency tree built successfully")
            self._print_tree_stats(root_node)
        
        return root_node
    
    def _print_tree_stats(self, root: DependencyNode) -> None:
        """Ağaç istatistiklerini yazdır"""
        total_packages = self._count_nodes(root)
        max_depth = self._get_max_depth(root)
        
        logger.info(f"\n📊 Tree Statistics:")
        logger.info(f"  Total packages: {total_packages}")
        logger.info(f"  Max depth: {max_depth}")
        logger.info(f"  Root package: {root.name}@{root.version}")
    
    def _count_nodes(self, node: DependencyNode) -> int:
        """Ağaçtaki toplam node sayısı"""
        count = 1
        for dep in node.dependencies:
            count += self._count_nodes(dep)
        return count
    
    def _get_max_depth(self, node: DependencyNode, current_depth: int = 0) -> int:
        """Ağacın maksimum derinliği"""
        if not node.dependencies:
            return current_depth
        
        max_d = current_depth
        for dep in node.dependencies:
            d = self._get_max_depth(dep, current_depth + 1)
            max_d = max(max_d, d)
        
        return max_d
    
    def get_all_dependencies(self, package_name: str, ecosystem: str = 'pypi',
                           include_versions: bool = True) -> List[str]:
        """
        Paketin tüm bağımlılıklarını düz liste olarak al
        
        Args:
            package_name: Paket adı
            ecosystem: 'pypi' veya 'npm'
            include_versions: Versiyon bilgisi dahil edilsin mi
            
        Returns:
            Bağımlılık listesi
        """
        tree = self.build_dependency_tree(package_name, None, ecosystem)
        
        if not tree:
            return []
        
        deps = []
        self._collect_dependencies(tree, deps, include_versions)
        
        # Deduplicate
        return list(set(deps))
    
    def _collect_dependencies(self, node: DependencyNode, deps: List[str], 
                            include_versions: bool) -> None:
        """Rekürsif olarak bağımlılıkları topla"""
        if include_versions:
            deps.append(f"{node.name}@{node.version}")
        else:
            deps.append(node.name)
        
        for dep in node.dependencies:
            self._collect_dependencies(dep, deps, include_versions)
    
    def analyze_package(self, package_name: str, version: Optional[str] = None,
                       ecosystem: str = 'pypi') -> Dict[str, Any]:
        """
        Paketi tam analiz et (download + extract + dependency tree)
        
        Args:
            package_name: Paket adı
            version: Versiyon
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            Analiz sonuçları
        """
        logger.section(f"Full Package Analysis: {package_name}")
        
        # Dependency tree oluştur
        tree = self.build_dependency_tree(package_name, version, ecosystem)
        
        if not tree or not tree.path:
            logger.error("Could not analyze package")
            return {}
        
        # Paket yapısını analiz et
        structure = self.extractor.extract_package_structure(tree.path)
        
        # Kaynak dosyaları bul
        source_files = self.extractor.find_source_files(tree.path, ecosystem)
        
        # Entry points bul
        entry_points = self.extractor.get_entry_points(tree.path, ecosystem)
        
        analysis = {
            'package': {
                'name': tree.name,
                'version': tree.version,
                'ecosystem': tree.ecosystem,
                'path': str(tree.path)
            },
            'structure': structure,
            'source_files': [str(f) for f in source_files],
            'entry_points': [str(f) for f in entry_points],
            'dependency_tree': tree.to_dict(),
            'stats': {
                'total_source_files': len(source_files),
                'total_dependencies': self._count_nodes(tree) - 1,  # Root hariç
                'max_dependency_depth': self._get_max_depth(tree)
            }
        }
        
        logger.success("Package analysis completed")
        
        return analysis
