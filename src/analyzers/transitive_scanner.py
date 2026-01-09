"""
Transitive Dependency Scanner
Ana paketin tüm alt bağımlılıklarını (transitive dependencies) rekürsif olarak tarar
"""

from pathlib import Path
from typing import Dict, List, Any, Set, Tuple
from dataclasses import dataclass
from ..dependency_parser import DependencyParser
from ..utils.logger import logger


@dataclass
class DependencyRisk:
    """Bağımlılık riski"""
    package_name: str
    version: str
    depth: int  # Bağımlılık derinliği
    risk_score: int
    issues: List[str]
    is_direct: bool  # Direct dependency mi, transitive mi


class TransitiveDependencyScanner:
    """Transitive dependency tarayıcısı"""
    
    def __init__(self, max_depth: int = 5):
        """
        Args:
            max_depth: Maksimum bağımlılık derinliği
        """
        self.max_depth = max_depth
        self.dependency_parser = DependencyParser(max_depth=max_depth)
        self.scanned_packages: Dict[Tuple[str, str], DependencyRisk] = {}
    
    def scan_full_dependency_tree(self, package_name: str, version: str,
                                  ecosystem: str = 'pypi') -> Dict[str, Any]:
        """
        Paketin tüm bağımlılık ağacını tara ve analiz et
        
        Args:
            package_name: Ana paket adı
            version: Versiyon
            ecosystem: 'pypi' veya 'npm'
            
        Returns:
            Bağımlılık analiz raporu
        """
        logger.section("Transitive Dependency Scan")
        logger.info(f"Scanning: {package_name}@{version}")
        logger.info(f"Max depth: {self.max_depth}")
        
        self.scanned_packages = {}
        
        # Bağımlılık ağacını oluştur
        tree = self.dependency_parser.build_dependency_tree(package_name, version, ecosystem)
        
        if not tree:
            logger.error("Could not build dependency tree")
            return {}
        
        # Ağacı rekürsif tara
        self._scan_node(tree, is_direct=True, depth=0)
        
        # Rapor oluştur
        report = self._generate_report()
        
        logger.success(f"Scanned {len(self.scanned_packages)} packages")
        
        return report
    
    def _scan_node(self, node, is_direct: bool = False, depth: int = 0) -> None:
        """Bağımlılık node'unu tara"""
        if depth > self.max_depth:
            return
        
        pkg_key = (node.name, node.version)
        
        # Zaten tarandıysa atla
        if pkg_key in self.scanned_packages:
            return
        
        # Bu paketi analiz et
        risk = self._analyze_package(node, is_direct, depth)
        self.scanned_packages[pkg_key] = risk
        
        # Alt bağımlılıkları tara
        for dep in node.dependencies:
            self._scan_node(dep, is_direct=False, depth=depth + 1)
    
    def _analyze_package(self, node, is_direct: bool, depth: int) -> DependencyRisk:
        """Tek bir paketi analiz et ve risk hesapla"""
        issues = []
        risk_score = 0
        
        # Package path varsa incelenebilir
        if node.path and node.path.exists():
            # Basit risk hesaplama (gerçek implementasyonda AST analizi yapılabilir)
            
            # Dosya sayısı
            py_files = list(node.path.rglob('*.py'))
            js_files = list(node.path.rglob('*.js'))
            total_files = len(py_files) + len(js_files)
            
            if total_files > 100:
                issues.append(f"Large package: {total_files} source files")
                risk_score += 5
            
            # Şüpheli dosya isimleri
            suspicious_files = []
            for file_path in list(node.path.rglob('*'))[:100]:
                if file_path.is_file():
                    name = file_path.name.lower()
                    if any(word in name for word in ['backdoor', 'exploit', 'payload', 'shell']):
                        suspicious_files.append(name)
            
            if suspicious_files:
                issues.append(f"Suspicious filenames: {', '.join(suspicious_files[:3])}")
                risk_score += 20
            
            # Binary dosyalar
            bin_files = list(node.path.rglob('*.so')) + list(node.path.rglob('*.dll'))
            if bin_files:
                issues.append(f"Contains {len(bin_files)} binary files")
                risk_score += 10
        
        # Depth bazlı risk
        if depth > 3:
            issues.append(f"Deep dependency (depth: {depth})")
            risk_score += 5
        
        # Versiyon kontrolü (pre-release)
        if any(pre in node.version.lower() for pre in ['alpha', 'beta', 'rc', 'dev']):
            issues.append(f"Pre-release version: {node.version}")
            risk_score += 15
        
        return DependencyRisk(
            package_name=node.name,
            version=node.version,
            depth=depth,
            risk_score=risk_score,
            issues=issues,
            is_direct=is_direct
        )
    
    def _generate_report(self) -> Dict[str, Any]:
        """Tarama raporunu oluştur"""
        total_packages = len(self.scanned_packages)
        direct_deps = [r for r in self.scanned_packages.values() if r.is_direct]
        transitive_deps = [r for r in self.scanned_packages.values() if not r.is_direct]
        
        # Risk seviyelerine göre grupla
        high_risk = [r for r in self.scanned_packages.values() if r.risk_score >= 20]
        medium_risk = [r for r in self.scanned_packages.values() if 10 <= r.risk_score < 20]
        low_risk = [r for r in self.scanned_packages.values() if r.risk_score < 10]
        
        # Derinlik analizi
        max_depth = max((r.depth for r in self.scanned_packages.values()), default=0)
        depth_distribution = {}
        for risk in self.scanned_packages.values():
            depth_distribution[risk.depth] = depth_distribution.get(risk.depth, 0) + 1
        
        return {
            'summary': {
                'total_packages': total_packages,
                'direct_dependencies': len(direct_deps),
                'transitive_dependencies': len(transitive_deps),
                'max_depth': max_depth,
                'high_risk_count': len(high_risk),
                'medium_risk_count': len(medium_risk),
                'low_risk_count': len(low_risk)
            },
            'depth_distribution': depth_distribution,
            'high_risk_packages': [self._risk_to_dict(r) for r in high_risk],
            'all_packages': [self._risk_to_dict(r) for r in self.scanned_packages.values()],
            'recommendations': self._generate_recommendations(high_risk, medium_risk)
        }
    
    def _risk_to_dict(self, risk: DependencyRisk) -> Dict[str, Any]:
        """DependencyRisk'i dict'e çevir"""
        return {
            'package': f"{risk.package_name}@{risk.version}",
            'depth': risk.depth,
            'risk_score': risk.risk_score,
            'is_direct': risk.is_direct,
            'issues': risk.issues
        }
    
    def _generate_recommendations(self, high_risk: List[DependencyRisk], 
                                 medium_risk: List[DependencyRisk]) -> List[str]:
        """Önerileri oluştur"""
        recommendations = []
        
        if high_risk:
            recommendations.append(
                f"⚠️  {len(high_risk)} high-risk dependencies detected - Review carefully"
            )
            for risk in high_risk[:3]:  # İlk 3
                recommendations.append(
                    f"  - {risk.package_name}@{risk.version}: {', '.join(risk.issues[:2])}"
                )
        
        if medium_risk:
            recommendations.append(
                f"⚡ {len(medium_risk)} medium-risk dependencies - Consider alternatives"
            )
        
        if not high_risk and not medium_risk:
            recommendations.append("✅ No high-risk transitive dependencies detected")
        
        return recommendations
