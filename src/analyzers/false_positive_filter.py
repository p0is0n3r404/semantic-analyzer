"""
False Positive Filter
Meşru kod değişikliklerini şüpheli olarak işaretlememek için context-aware filtreleme
README/dokümantasyon ile tutarlılık kontrolü
"""

import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass
from ..utils.logger import logger


@dataclass
class ContextEvidence:
    """Context kanıtı"""
    source: str  # 'readme', 'changelog', 'docs', 'comments'
    evidence_type: str  # 'feature_mention', 'api_documentation', 'code_comment'
    content: str
    confidence: float  # 0.0 - 1.0


class FalsePositiveFilter:
    """False positive filtreleme sistemi"""
    
    # Meşru amaçlar için kullanılan pattern'ler
    LEGITIMATE_USE_CASES = {
        'network': [
            'update checker', 'telemetry', 'analytics', 'crash reporting',
            'api client', 'http client', 'rest client', 'webhook',
            'download', 'cdn', 'package manager'
        ],
        'filesystem': [
            'config file', 'cache', 'log file', 'database',
            'temp file', 'user data', 'preferences', 'settings'
        ],
        'process': [
            'build tool', 'compiler', 'bundler', 'minifier',
            'test runner', 'linter', 'formatter'
        ],
        'crypto': [
            'password hashing', 'token generation', 'uuid',
            'checksum', 'signature verification', 'encryption'
        ]
    }
    
    # Meşru API pattern'leri
    LEGITIMATE_API_PATTERNS = [
        r'(github|gitlab|bitbucket)\.com',
        r'(npmjs|pypi)\.org',
        r'api\.(.*?)\.com',  # Genel API endpoint'leri
        r'cdn\.',
        r'update\.',
        r'telemetry\.',
        r'analytics\.'
    ]
    
    def __init__(self):
        self.context_evidence: List[ContextEvidence] = []
    
    def analyze_context(self, package_path: Path) -> Dict[str, Any]:
        """
        Paket context'ini analiz et
        
        Args:
            package_path: Paket dizini
            
        Returns:
            Context analizi
        """
        logger.info("Analyzing package context for false positive filtering...")
        
        self.context_evidence = []
        
        # README analizi
        readme_evidence = self._analyze_readme(package_path)
        self.context_evidence.extend(readme_evidence)
        
        # CHANGELOG analizi
        changelog_evidence = self._analyze_changelog(package_path)
        self.context_evidence.extend(changelog_evidence)
        
        # Kod yorumları analizi
        comment_evidence = self._analyze_code_comments(package_path)
        self.context_evidence.extend(comment_evidence)
        
        # Package metadata analizi
        metadata_evidence = self._analyze_package_metadata(package_path)
        self.context_evidence.extend(metadata_evidence)
        
        return {
            'total_evidence': len(self.context_evidence),
            'evidence_by_source': self._group_by_source(),
            'evidence': [self._evidence_to_dict(e) for e in self.context_evidence]
        }
    
    def filter_findings(self, dangerous_calls: List[Dict[str, Any]], 
                       context_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Tehlikeli call'ları context'e göre filtrele
        
        Args:
            dangerous_calls: Tespit edilen tehlikeli çağrılar
            context_analysis: Context analizi
            
        Returns:
            Filtrelenmiş sonuçlar
        """
        logger.info("Filtering dangerous calls with context awareness...")
        
        filtered = []
        false_positives = []
        
        for call in dangerous_calls:
            is_legitimate = self._check_legitimacy(call, context_analysis)
            
            if is_legitimate:
                false_positives.append({
                    **call,
                    'filtered_reason': is_legitimate['reason'],
                    'confidence': is_legitimate['confidence']
                })
            else:
                filtered.append(call)
        
        logger.info(f"Filtered: {len(filtered)} suspicious, {len(false_positives)} legitimate")
        
        return {
            'suspicious_calls': filtered,
            'legitimate_calls': false_positives,
            'filter_stats': {
                'total_calls': len(dangerous_calls),
                'suspicious_count': len(filtered),
                'false_positive_count': len(false_positives),
                'confidence_threshold': 0.7
            }
        }
    
    def _analyze_readme(self, package_path: Path) -> List[ContextEvidence]:
        """README dosyasını analiz et"""
        evidence = []
        
        # README dosyası ara
        readme_files = list(package_path.rglob('README*'))
        
        for readme_path in readme_files[:3]:  # İlk 3 README
            try:
                content = readme_path.read_text(encoding='utf-8', errors='ignore').lower()
                
                # Feature mentions
                for category, keywords in self.LEGITIMATE_USE_CASES.items():
                    for keyword in keywords:
                        if keyword in content:
                            evidence.append(ContextEvidence(
                                source='readme',
                                evidence_type='feature_mention',
                                content=f"{category}: {keyword}",
                                confidence=0.8
                            ))
                
                # API documentation
                for pattern in self.LEGITIMATE_API_PATTERNS:
                    if re.search(pattern, content):
                        evidence.append(ContextEvidence(
                            source='readme',
                            evidence_type='api_documentation',
                            content=f"API endpoint: {pattern}",
                            confidence=0.9
                        ))
            
            except Exception:
                pass
        
        return evidence
    
    def _analyze_changelog(self, package_path: Path) -> List[ContextEvidence]:
        """CHANGELOG dosyasını analiz et"""
        evidence = []
        
        changelog_files = list(package_path.rglob('CHANGELOG*')) + \
                         list(package_path.rglob('HISTORY*'))
        
        for changelog_path in changelog_files[:2]:
            try:
                content = changelog_path.read_text(encoding='utf-8', errors='ignore').lower()
                
                # Version mentions ile feature değişikliklerini eşleştir
                version_sections = re.findall(r'##?\s*\[?(\d+\.\d+.*?)\]?.*?\n(.*?)(?=##|\Z)', 
                                             content, re.DOTALL)
                
                for version, changes in version_sections[:5]:  # Son 5 versiyon
                    # Yeni feature'lar
                    if any(word in changes for word in ['add', 'new', 'feature', 'support']):
                        evidence.append(ContextEvidence(
                            source='changelog',
                            evidence_type='feature_mention',
                            content=f"v{version}: New features documented",
                            confidence=0.85
                        ))
            
            except Exception:
                pass
        
        return evidence
    
    def _analyze_code_comments(self, package_path: Path) -> List[ContextEvidence]:
        """Kod yorumlarını analiz et"""
        evidence = []
        
        # Python dosyalarını tara
        py_files = list(package_path.rglob('*.py'))[:20]  # İlk 20 dosya
        
        for py_file in py_files:
            try:
                content = py_file.read_text(encoding='utf-8', errors='ignore')
                
                # Docstring'leri bul
                docstrings = re.findall(r'"""(.*?)"""', content, re.DOTALL)
                
                for docstring in docstrings:
                    docstring_lower = docstring.lower()
                    
                    # API kullanımı açıklamaları
                    if any(word in docstring_lower for word in ['api', 'endpoint', 'request', 'http']):
                        evidence.append(ContextEvidence(
                            source='code_comments',
                            evidence_type='api_documentation',
                            content=f"API usage documented in {py_file.name}",
                            confidence=0.75
                        ))
            
            except Exception:
                pass
        
        return evidence
    
    def _analyze_package_metadata(self, package_path: Path) -> List[ContextEvidence]:
        """Package metadata'sını analiz et"""
        evidence = []
        
        # setup.py
        setup_py = package_path / 'setup.py'
        if setup_py.exists():
            try:
                content = setup_py.read_text(encoding='utf-8', errors='ignore').lower()
                
                # Description'dan purpose anla
                desc_match = re.search(r'description\s*=\s*["\'](.+?)["\']', content)
                if desc_match:
                    description = desc_match.group(1)
                    evidence.append(ContextEvidence(
                        source='metadata',
                        evidence_type='feature_mention',
                        content=f"Package purpose: {description}",
                        confidence=0.9
                    ))
            except Exception:
                pass
        
        # package.json
        package_json = package_path / 'package.json'
        if package_json.exists():
            try:
                import json
                with open(package_json, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    description = data.get('description', '')
                    if description:
                        evidence.append(ContextEvidence(
                            source='metadata',
                            evidence_type='feature_mention',
                            content=f"Package purpose: {description}",
                            confidence=0.9
                        ))
            except Exception:
                pass
        
        return evidence
    
    def _check_legitimacy(self, call: Dict[str, Any], 
                         context_analysis: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Call'ın meşru olup olmadığını kontrol et
        
        Returns:
            Meşruyse: {'reason': str, 'confidence': float}, değilse: None
        """
        category = call.get('category', '')
        func_name = call.get('function_name', '').lower()
        code_context = call.get('code_context', '').lower()
        
        # Context evidence'ı kontrol et
        relevant_evidence = [
            e for e in self.context_evidence
            if category in e.content.lower()
        ]
        
        if not relevant_evidence:
            return None
        
        # Confidence hesapla
        avg_confidence = sum(e.confidence for e in relevant_evidence) / len(relevant_evidence)
        
        # Threshold kontrolü
        if avg_confidence >= 0.7 and len(relevant_evidence) >= 2:
            # Ek kontroller
            
            # Network calls - API endpoint kontrolü
            if category == 'network':
                for pattern in self.LEGITIMATE_API_PATTERNS:
                    if re.search(pattern, code_context):
                        return {
                            'reason': f'Legitimate API call to known endpoint',
                            'confidence': avg_confidence
                        }
            
            # Filesystem - config/cache pattern'leri
            if category == 'filesystem':
                if any(word in code_context for word in ['config', 'cache', '.', 'tmp', 'temp']):
                    return {
                        'reason': 'Legitimate config/cache file operation',
                        'confidence': avg_confidence
                    }
            
            # Crypto - hashing/uuid
            if category == 'crypto':
                if any(word in func_name for word in ['hash', 'uuid', 'md5', 'sha']):
                    return {
                        'reason': 'Legitimate hashing/UUID generation',
                        'confidence': avg_confidence
                    }
            
            # Generic evidence-based filtering
            if len(relevant_evidence) >= 3:
                return {
                    'reason': f'Documented feature with {len(relevant_evidence)} supporting evidence',
                    'confidence': avg_confidence
                }
        
        return None
    
    def _group_by_source(self) -> Dict[str, int]:
        """Evidence'ı source'a göre grupla"""
        groups = {}
        for evidence in self.context_evidence:
            groups[evidence.source] = groups.get(evidence.source, 0) + 1
        return groups
    
    def _evidence_to_dict(self, evidence: ContextEvidence) -> Dict[str, Any]:
        """Evidence'ı dict'e çevir"""
        return {
            'source': evidence.source,
            'type': evidence.evidence_type,
            'content': evidence.content,
            'confidence': evidence.confidence
        }
