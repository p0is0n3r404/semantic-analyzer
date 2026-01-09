"""
Behavioral Scorer
Paket davranışlarını puanlayan ve risk seviyesini belirleyen modül
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from ..utils.logger import logger


@dataclass
class RiskFactor:
    """Risk faktörü"""
    name: str
    category: str
    severity: str  # 'critical', 'high', 'medium', 'low'
    score: int  # 0-100
    description: str
    evidence: List[str] = field(default_factory=list)


@dataclass
class BehavioralScore:
    """Davranışsal skor"""
    total_score: int  # 0-100
    risk_level: str  # 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'SAFE'
    factors: List[RiskFactor] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    is_malicious: bool = False


class BehavioralScorer:
    """Davranışsal puanlama sistemi"""
    
    # Risk skorları (0-100)
    RISK_SCORES = {
        'critical_function': 40,  # eval, exec, os.system
        'network_access': 20,      # socket, requests
        'filesystem_write': 15,    # open with write
        'filesystem_read_sensitive': 25,  # /etc/passwd okuma
        'process_execution': 30,   # subprocess
        'obfuscation': 35,         # Kod obfuscation
        'crypto_operation': 10,    # Şifreleme işlemi
        'sensitive_data': 15,      # Hardcoded secrets
        
        # Kombinasyon skorları (birden fazla şüpheli davranış)
        'network_and_filesystem': 30,  # Hem network hem dosya
        'obfuscation_and_eval': 50,    # Obfuscation + eval
        'sensitive_read_and_network': 45,  # Hassas dosya okuma + network
    }
    
    # Risk seviyeleri
    RISK_LEVELS = {
        (80, 100): 'CRITICAL',
        (60, 79): 'HIGH',
        (40, 59): 'MEDIUM',
        (20, 39): 'LOW',
        (0, 19): 'SAFE'
    }
    
    def __init__(self):
        self.factors: List[RiskFactor] = []
    
    def score_package(self, ast_analysis: Dict[str, Any], 
                     diff_analysis: Optional[Dict[str, Any]] = None) -> BehavioralScore:
        """
        Paketi puanla
        
        Args:
            ast_analysis: AST analiz sonuçları
            diff_analysis: Diff analiz sonuçları (opsiyonel)
            
        Returns:
            BehavioralScore
        """
        logger.section("Behavioral Scoring")
        
        self.factors = []
        total_score = 0
        
        # AST analizinden skorla
        ast_score = self._score_ast_analysis(ast_analysis)
        total_score += ast_score
        
        # Diff analizinden skorla (varsa)
        if diff_analysis:
            diff_score = self._score_diff_analysis(diff_analysis)
            total_score += diff_score
        
        # Kombinasyon skorları
        combo_score = self._score_combinations(ast_analysis, diff_analysis)
        total_score += combo_score
        
        # Max 100
        total_score = min(total_score, 100)
        
        # Risk seviyesini belirle
        risk_level = self._determine_risk_level(total_score)
        is_malicious = total_score >= 60
        
        # Öneriler oluştur
        recommendations = self._generate_recommendations()
        
        behavior_score = BehavioralScore(
            total_score=total_score,
            risk_level=risk_level,
            factors=self.factors,
            recommendations=recommendations,
            is_malicious=is_malicious
        )
        
        logger.info(f"Total Risk Score: {total_score}/100")
        logger.info(f"Risk Level: {risk_level}")
        
        if is_malicious:
            logger.warning("⚠️  PACKAGE FLAGGED AS POTENTIALLY MALICIOUS")
        
        return behavior_score
    
    def _score_ast_analysis(self, ast_analysis: Dict[str, Any]) -> int:
        """AST analizinden skor hesapla"""
        score = 0
        
        summary = ast_analysis.get('summary', {})
        dangerous_calls = ast_analysis.get('dangerous_calls', [])
        security_issues = ast_analysis.get('security_issues', [])
        
        # Tehlikeli fonksiyon çağrıları
        for call in dangerous_calls:
            if call['category'] == 'eval':
                score += self.RISK_SCORES['critical_function']
                self.factors.append(RiskFactor(
                    name='Critical Function Usage',
                    category='eval',
                    severity='critical',
                    score=self.RISK_SCORES['critical_function'],
                    description=f"Use of {call['function_name']} at {call['file_path']}:{call['line_number']}",
                    evidence=[call['code_context']]
                ))
            
            elif call['category'] == 'network':
                score += self.RISK_SCORES['network_access']
                self.factors.append(RiskFactor(
                    name='Network Access',
                    category='network',
                    severity='high',
                    score=self.RISK_SCORES['network_access'],
                    description=f"Network operation: {call['function_name']}",
                    evidence=[call['code_context']]
                ))
            
            elif call['category'] == 'process':
                score += self.RISK_SCORES['process_execution']
                self.factors.append(RiskFactor(
                    name='Process Execution',
                    category='process',
                    severity='critical',
                    score=self.RISK_SCORES['process_execution'],
                    description=f"Process execution: {call['function_name']}",
                    evidence=[call['code_context']]
                ))
            
            elif call['category'] == 'filesystem':
                score += self.RISK_SCORES['filesystem_write']
                self.factors.append(RiskFactor(
                    name='Filesystem Access',
                    category='filesystem',
                    severity='medium',
                    score=self.RISK_SCORES['filesystem_write'],
                    description=f"Filesystem operation: {call['function_name']}",
                    evidence=[call['code_context']]
                ))
            
            # Obfuscation varsa ek skor
            if call.get('is_obfuscated'):
                score += self.RISK_SCORES['obfuscation']
                self.factors.append(RiskFactor(
                    name='Code Obfuscation',
                    category='obfuscation',
                    severity='critical',
                    score=self.RISK_SCORES['obfuscation'],
                    description='Obfuscated code detected',
                    evidence=[call['code_context']]
                ))
        
        # Güvenlik sorunları
        for issue in security_issues:
            if issue['issue_type'] == 'sensitive_data':
                score += self.RISK_SCORES['sensitive_data']
                self.factors.append(RiskFactor(
                    name='Sensitive Data Exposure',
                    category='sensitive_data',
                    severity='medium',
                    score=self.RISK_SCORES['sensitive_data'],
                    description=issue['description'],
                    evidence=[issue['code_snippet']]
                ))
        
        return score
    
    def _score_diff_analysis(self, diff_analysis: Dict[str, Any]) -> int:
        """Diff analizinden skor hesapla"""
        score = 0
        
        summary = diff_analysis.get('summary', {})
        changes = diff_analysis.get('changes', [])
        function_changes = diff_analysis.get('function_changes', [])
        
        # Yeni eklenen dosyalar riskli olabilir
        added_files = summary.get('added_files', 0)
        if added_files > 5:
            score += 10
            self.factors.append(RiskFactor(
                name='Multiple New Files',
                category='diff',
                severity='low',
                score=10,
                description=f'{added_files} new files added',
                evidence=[]
            ))
        
        # Fonksiyon değişikliklerini incele
        for func_change in function_changes:
            # Yeni eklenen network çağrıları
            if 'network_access' in func_change.get('behavioral_changes', []):
                score += 15
                self.factors.append(RiskFactor(
                    name='New Network Access',
                    category='network',
                    severity='high',
                    score=15,
                    description=f"New network access in {func_change['function_name']}",
                    evidence=func_change.get('added_calls', [])
                ))
            
            # Yeni process execution
            if 'process_execution' in func_change.get('behavioral_changes', []):
                score += 20
                self.factors.append(RiskFactor(
                    name='New Process Execution',
                    category='process',
                    severity='high',
                    score=20,
                    description=f"New process execution in {func_change['function_name']}",
                    evidence=func_change.get('added_calls', [])
                ))
        
        # Risk pattern'leri
        risk_summary = diff_analysis.get('risk_summary', {})
        for category, count in risk_summary.items():
            if count > 0:
                category_score = min(count * 5, 20)  # Her pattern max 20 puan
                score += category_score
        
        return score
    
    def _score_combinations(self, ast_analysis: Dict[str, Any], 
                           diff_analysis: Optional[Dict[str, Any]]) -> int:
        """Kombinasyon skorları (birden fazla şüpheli davranış)"""
        score = 0
        
        # Kategorileri belirle
        categories = set()
        
        for call in ast_analysis.get('dangerous_calls', []):
            categories.add(call['category'])
        
        # Network + Filesystem = Şüpheli (veri sızdırma olabilir)
        if 'network' in categories and 'filesystem' in categories:
            score += self.RISK_SCORES['network_and_filesystem']
            self.factors.append(RiskFactor(
                name='Network + Filesystem Combination',
                category='combination',
                severity='high',
                score=self.RISK_SCORES['network_and_filesystem'],
                description='Both network access and filesystem operations detected',
                evidence=['Potential data exfiltration pattern']
            ))
        
        # Obfuscation + eval = Yüksek risk
        has_obfuscation = any(
            call.get('is_obfuscated') 
            for call in ast_analysis.get('dangerous_calls', [])
        )
        if has_obfuscation and 'eval' in categories:
            score += self.RISK_SCORES['obfuscation_and_eval']
            self.factors.append(RiskFactor(
                name='Obfuscation + Dynamic Execution',
                category='combination',
                severity='critical',
                score=self.RISK_SCORES['obfuscation_and_eval'],
                description='Obfuscated code with dynamic execution (eval/exec)',
                evidence=['Highly suspicious backdoor pattern']
            ))
        
        # Hassas dosya okuma + Network
        has_sensitive_read = any(
            '/etc/passwd' in issue.get('code_snippet', '') or 
            '/etc/shadow' in issue.get('code_snippet', '')
            for issue in ast_analysis.get('security_issues', [])
        )
        if has_sensitive_read and 'network' in categories:
            score += self.RISK_SCORES['sensitive_read_and_network']
            self.factors.append(RiskFactor(
                name='Sensitive File Read + Network',
                category='combination',
                severity='critical',
                score=self.RISK_SCORES['sensitive_read_and_network'],
                description='Reading sensitive files with network access',
                evidence=['Credential theft pattern detected']
            ))
        
        return score
    
    def _determine_risk_level(self, score: int) -> str:
        """Skora göre risk seviyesini belirle"""
        for (min_score, max_score), level in self.RISK_LEVELS.items():
            if min_score <= score <= max_score:
                return level
        return 'SAFE'
    
    def _generate_recommendations(self) -> List[str]:
        """Risk faktörlerine göre öneriler oluştur"""
        recommendations = []
        
        categories = set(factor.category for factor in self.factors)
        
        if 'eval' in categories:
            recommendations.append("🚨 Avoid eval() and exec() - use safer alternatives like ast.literal_eval()")
        
        if 'network' in categories:
            recommendations.append("🔍 Review all network operations - ensure they're necessary and secure")
        
        if 'process' in categories:
            recommendations.append("⚠️  Subprocess calls detected - validate all inputs to prevent command injection")
        
        if 'obfuscation' in categories:
            recommendations.append("🔴 Obfuscated code detected - this is highly suspicious and may hide malicious intent")
        
        if 'combination' in categories:
            recommendations.append("🚫 Multiple suspicious patterns detected together - thoroughly review before using")
        
        if not recommendations:
            recommendations.append("✅ No major security concerns detected")
        
        return recommendations
    
    def to_dict(self, score: BehavioralScore) -> Dict[str, Any]:
        """BehavioralScore'u dict'e çevir"""
        return {
            'total_score': score.total_score,
            'risk_level': score.risk_level,
            'is_malicious': score.is_malicious,
            'factors': [
                {
                    'name': f.name,
                    'category': f.category,
                    'severity': f.severity,
                    'score': f.score,
                    'description': f.description,
                    'evidence': f.evidence
                }
                for f in score.factors
            ],
            'recommendations': score.recommendations
        }
