"""
Main Analyzer
Tüm analiz modüllerini birleştiren ana modül
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
import json
from .diff_engine import DiffEngine
from .ast_analyzer import ASTAnalyzer
from .behavioral_scorer import BehavioralScorer
from .ai_integration import AIIntegration, AIAnalysisRequest
from ..dependency_parser import DependencyParser
from ..utils.logger import logger
from ..utils.cache import Cache


class SemanticAnalyzer:
    """Ana semantik analiz sınıfı - tüm modülleri birleştirir"""
    
    def __init__(self, ecosystem: str = 'python', use_ai: bool = False, llm_client: Optional[Any] = None):
        """
        Args:
            ecosystem: 'python' veya 'javascript'
            use_ai: AI analizi kullan
            llm_client: LLM client (opsiyonel)
        """
        self.ecosystem = ecosystem
        self.use_ai = use_ai
        
        # Modülleri initialize et
        self.dependency_parser = DependencyParser()
        self.diff_engine = DiffEngine()
        self.ast_analyzer = ASTAnalyzer(ecosystem)
        self.behavioral_scorer = BehavioralScorer()
        self.ai_integration = AIIntegration(llm_client) if use_ai else None
    
    def analyze_package(self, package_name: str, version: Optional[str] = None) -> Dict[str, Any]:
        """
        Paketi tam analiz et (download + AST + scoring)
        
        Args:
            package_name: Paket adı
            version: Versiyon (opsiyonel)
            
        Returns:
            Tam analiz raporu
        """
        logger.section(f"=== FULL PACKAGE ANALYSIS: {package_name} ===")
        
        # 1. Paketi indir ve parse et
        logger.info("Step 1/4: Downloading package...")
        package_analysis = self.dependency_parser.analyze_package(
            package_name, version, self.ecosystem
        )
        
        if not package_analysis or not package_analysis.get('package'):
            logger.error("Could not download/parse package")
            return {}
        
        package_path = Path(package_analysis['package']['path'])
        
        # 2. AST analizi
        logger.info("Step 2/4: Performing AST analysis...")
        ast_results = self.ast_analyzer.analyze_directory(package_path)
        
        # 3. Davranışsal skorlama
        logger.info("Step 3/4: Calculating behavioral score...")
        behavior_score = self.behavioral_scorer.score_package(ast_results)
        
        # 4. AI analizi (opsiyonel)
        ai_results = None
        if self.use_ai and self.ai_integration:
            logger.info("Step 4/4: AI-powered analysis...")
            ai_results = self._perform_ai_analysis(ast_results, package_path)
        
        # Rapor oluştur
        report = {
            'package_info': package_analysis['package'],
            'dependency_tree': package_analysis.get('dependency_tree'),
            'structure': package_analysis.get('structure'),
            'statistics': package_analysis.get('stats'),
            'ast_analysis': ast_results,
            'behavioral_score': self.behavioral_scorer.to_dict(behavior_score),
            'ai_analysis': ai_results,
            'final_verdict': self._generate_final_verdict(behavior_score, ai_results)
        }
        
        self._print_summary(report)
        
        return report
    
    def compare_versions(self, package_name: str, old_version: str, new_version: str) -> Dict[str, Any]:
        """
        İki versiyon arasında diff analizi yap
        
        Args:
            package_name: Paket adı
            old_version: Eski versiyon
            new_version: Yeni versiyon
            
        Returns:
            Diff analiz raporu
        """
        logger.section(f"=== VERSION COMPARISON: {package_name} {old_version} vs {new_version} ===")
        
        # Her iki versiyonu da indir
        logger.info(f"Downloading {old_version}...")
        old_node = self.dependency_parser.parse_package(package_name, old_version, self.ecosystem)
        
        logger.info(f"Downloading {new_version}...")
        new_node = self.dependency_parser.parse_package(package_name, new_version, self.ecosystem)
        
        if not old_node or not new_node or not old_node.path or not new_node.path:
            logger.error("Could not download both versions")
            return {}
        
        # Diff analizi
        logger.info("Analyzing differences...")
        diff_results = self.diff_engine.analyze_diff(
            old_node.path, new_node.path, self.ecosystem
        )
        
        # Yeni versiyonun AST analizi
        logger.info("Analyzing new version...")
        new_ast = self.ast_analyzer.analyze_directory(new_node.path)
        
        # Davranışsal skorlama (diff dahil)
        logger.info("Calculating risk score...")
        behavior_score = self.behavioral_scorer.score_package(new_ast, diff_results)
        
        # AI diff analizi (opsiyonel)
        ai_results = None
        if self.use_ai and self.ai_integration:
            logger.info("AI-powered diff analysis...")
            ai_results = self._perform_ai_diff_analysis(diff_results, old_version, new_version)
        
        report = {
            'package_name': package_name,
            'old_version': old_version,
            'new_version': new_version,
            'diff_analysis': diff_results,
            'ast_analysis': new_ast,
            'behavioral_score': self.behavioral_scorer.to_dict(behavior_score),
            'ai_analysis': ai_results,
            'update_verdict': self._generate_update_verdict(behavior_score, diff_results, ai_results)
        }
        
        self._print_diff_summary(report)
        
        return report
    
    def _perform_ai_analysis(self, ast_results: Dict[str, Any], package_path: Path) -> Dict[str, Any]:
        """AI analizi gerçekleştir"""
        if not self.ai_integration:
            return {}
        
        # En şüpheli kod parçalarını seç
        dangerous_calls = ast_results.get('dangerous_calls', [])[:5]  # İlk 5
        
        requests = []
        for call in dangerous_calls:
            request = AIAnalysisRequest(
                code_snippet=call.get('code_context', ''),
                context=f"Found in {call.get('file_path')}",
                file_path=call.get('file_path', ''),
                suspicious_patterns=[call.get('function_name', '')]
            )
            requests.append(request)
        
        if not requests:
            return {'note': 'No suspicious code found for AI analysis'}
        
        # Batch analiz
        responses = self.ai_integration.batch_analyze(requests, self.ecosystem)
        
        # Rapor oluştur
        return self.ai_integration.create_analysis_report(responses)
    
    def _perform_ai_diff_analysis(self, diff_results: Dict[str, Any], 
                                 old_version: str, new_version: str) -> Dict[str, Any]:
        """AI diff analizi"""
        if not self.ai_integration:
            return {}
        
        # Diff özeti oluştur
        summary_parts = []
        summary_parts.append(f"Added files: {diff_results['summary']['added_files']}")
        summary_parts.append(f"Modified files: {diff_results['summary']['modified_files']}")
        summary_parts.append(f"High risk changes: {diff_results['summary']['high_risk_changes']}")
        
        changes_summary = '\n'.join(summary_parts)
        risk_indicators = []
        
        for change in diff_results.get('changes', [])[:10]:  # İlk 10
            if change.get('risk_indicators'):
                risk_indicators.extend(change['risk_indicators'])
        
        # Prompt oluştur
        prompt = self.ai_integration.generate_diff_analysis_prompt(
            old_version, new_version, changes_summary, risk_indicators
        )
        
        # AI'dan analiz al
        response = self.ai_integration.analyze_with_llm(prompt)
        
        if response:
            return {
                'verdict': response.verdict,
                'confidence': response.confidence,
                'reasoning': response.reasoning,
                'threats': response.identified_threats,
                'recommendations': response.recommendations
            }
        
        return {}
    
    def _generate_final_verdict(self, behavior_score, ai_results) -> Dict[str, Any]:
        """Final verdict oluştur"""
        verdict = {
            'is_safe': behavior_score.risk_level in ['SAFE', 'LOW'],
            'risk_level': behavior_score.risk_level,
            'total_score': behavior_score.total_score,
            'is_flagged_malicious': behavior_score.is_malicious,
            'recommendation': ''
        }
        
        if behavior_score.total_score >= 80:
            verdict['recommendation'] = '🚨 DO NOT USE - Critical security risks detected'
        elif behavior_score.total_score >= 60:
            verdict['recommendation'] = '⛔ HIGH RISK - Thoroughly review before using'
        elif behavior_score.total_score >= 40:
            verdict['recommendation'] = '⚠️  MEDIUM RISK - Use with caution'
        elif behavior_score.total_score >= 20:
            verdict['recommendation'] = '⚡ LOW RISK - Minor concerns detected'
        else:
            verdict['recommendation'] = '✅ SAFE - No significant security concerns'
        
        # AI verdict varsa ekle
        if ai_results and 'summary' in ai_results:
            verdict['ai_verdict'] = {
                'malicious_count': ai_results['summary'].get('malicious_count', 0),
                'suspicious_count': ai_results['summary'].get('suspicious_count', 0)
            }
        
        return verdict
    
    def _generate_update_verdict(self, behavior_score, diff_results, ai_results) -> Dict[str, Any]:
        """Update verdict oluştur"""
        high_risk_changes = diff_results.get('summary', {}).get('high_risk_changes', 0)
        
        verdict = {
            'is_safe_update': behavior_score.risk_level in ['SAFE', 'LOW'] and high_risk_changes == 0,
            'risk_level': behavior_score.risk_level,
            'high_risk_changes': high_risk_changes,
            'recommendation': ''
        }
        
        if high_risk_changes > 5 or behavior_score.total_score >= 60:
            verdict['recommendation'] = '🚫 BLOCK UPDATE - Suspicious changes detected'
        elif high_risk_changes > 2 or behavior_score.total_score >= 40:
            verdict['recommendation'] = '⚠️  REVIEW UPDATE - Manual review recommended'
        else:
            verdict['recommendation'] = '✅ SAFE UPDATE - Proceed with normal caution'
        
        return verdict
    
    def _print_summary(self, report: Dict[str, Any]) -> None:
        """Analiz özetini yazdır"""
        logger.section("ANALYSIS SUMMARY")
        
        package = report.get('package_info', {})
        logger.info(f"Package: {package.get('name')} {package.get('version')}")
        
        ast_summary = report.get('ast_analysis', {}).get('summary', {})
        logger.info(f"Dangerous calls: {ast_summary.get('total_dangerous_calls', 0)}")
        logger.info(f"Security issues: {ast_summary.get('total_security_issues', 0)}")
        
        score = report.get('behavioral_score', {})
        logger.info(f"Risk Score: {score.get('total_score', 0)}/100")
        logger.info(f"Risk Level: {score.get('risk_level', 'UNKNOWN')}")
        
        verdict = report.get('final_verdict', {})
        recommendation = verdict.get('recommendation', '')
        logger.info(f"\n{recommendation}\n")
    
    def _print_diff_summary(self, report: Dict[str, Any]) -> None:
        """Diff analiz özetini yazdır"""
        logger.section("DIFF ANALYSIS SUMMARY")
        
        logger.info(f"Package: {report.get('package_name')}")
        logger.info(f"Comparing: {report.get('old_version')} → {report.get('new_version')}")
        
        diff_summary = report.get('diff_analysis', {}).get('summary', {})
        logger.info(f"Added files: {diff_summary.get('added_files', 0)}")
        logger.info(f"Modified files: {diff_summary.get('modified_files', 0)}")
        logger.info(f"High risk changes: {diff_summary.get('high_risk_changes', 0)}")
        
        score = report.get('behavioral_score', {})
        logger.info(f"Risk Score: {score.get('total_score', 0)}/100")
        
        verdict = report.get('update_verdict', {})
        recommendation = verdict.get('recommendation', '')
        logger.info(f"\n{recommendation}\n")
    
    def save_report(self, report: Dict[str, Any], output_path: str) -> None:
        """Raporu dosyaya kaydet"""
        output_file = Path(output_path)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.success(f"Report saved to {output_path}")
