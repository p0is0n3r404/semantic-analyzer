"""
Semantic Dependency Analyzer - Main CLI
Davranışsal analiz ile kötü amaçlı paket tespiti
"""

import sys
import argparse
import json
from pathlib import Path

# Parent dizini path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from src.analyzers.semantic_analyzer import SemanticAnalyzer
from src.analyzers.evasion_detector import EvasionDetector
from src.analyzers.transitive_scanner import TransitiveDependencyScanner
from src.analyzers.false_positive_filter import FalsePositiveFilter
from src.utils.logger import logger


def main():
    parser = argparse.ArgumentParser(
        description='🔍 Semantic Dependency Analyzer - Behavioral Malware Detection',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze a Python package
  python main.py analyze requests --ecosystem pypi
  
  # Compare two versions
  python main.py compare requests 2.28.0 2.31.0 --ecosystem pypi
  
  # Deep scan with transitive dependencies
  python main.py deep-scan flask --max-depth 5
  
  # Enable AI-powered analysis
  python main.py analyze django --ai --api-key YOUR_KEY
  
  # Detect evasion techniques
  python main.py evasion-check ./package-dir
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze a single package')
    analyze_parser.add_argument('package', help='Package name')
    analyze_parser.add_argument('--version', '-v', help='Package version (optional)')
    analyze_parser.add_argument('--ecosystem', '-e', choices=['pypi', 'npm'], default='pypi',
                              help='Package ecosystem (default: pypi)')
    analyze_parser.add_argument('--output', '-o', help='Output JSON file')
    analyze_parser.add_argument('--ai', action='store_true', help='Enable AI analysis')
    analyze_parser.add_argument('--api-key', help='LLM API key (for AI analysis)')
    
    # Compare command
    compare_parser = subparsers.add_parser('compare', help='Compare two package versions')
    compare_parser.add_argument('package', help='Package name')
    compare_parser.add_argument('old_version', help='Old version')
    compare_parser.add_argument('new_version', help='New version')
    compare_parser.add_argument('--ecosystem', '-e', choices=['pypi', 'npm'], default='pypi')
    compare_parser.add_argument('--output', '-o', help='Output JSON file')
    compare_parser.add_argument('--ai', action='store_true', help='Enable AI diff analysis')
    
    # Deep scan command
    deep_scan_parser = subparsers.add_parser('deep-scan', help='Scan package + all transitive dependencies')
    deep_scan_parser.add_argument('package', help='Package name')
    deep_scan_parser.add_argument('--version', '-v', help='Package version (optional)')
    deep_scan_parser.add_argument('--ecosystem', '-e', choices=['pypi', 'npm'], default='pypi')
    deep_scan_parser.add_argument('--max-depth', type=int, default=5, help='Max dependency depth')
    deep_scan_parser.add_argument('--output', '-o', help='Output JSON file')
    
    # Evasion check command
    evasion_parser = subparsers.add_parser('evasion-check', help='Check for evasion techniques')
    evasion_parser.add_argument('path', help='Package directory path')
    evasion_parser.add_argument('--output', '-o', help='Output JSON file')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Command routing
    if args.command == 'analyze':
        handle_analyze(args)
    elif args.command == 'compare':
        handle_compare(args)
    elif args.command == 'deep-scan':
        handle_deep_scan(args)
    elif args.command == 'evasion-check':
        handle_evasion_check(args)


def handle_analyze(args):
    """Analyze command handler"""
    logger.section(f"🔍 ANALYZING: {args.package}")
    
    # LLM client setup (opsiyonel)
    llm_client = None
    if args.ai and args.api_key:
        from src.analyzers.ai_integration import setup_openai_client
        llm_client = setup_openai_client(args.api_key)
    
    # Analyzer oluştur
    analyzer = SemanticAnalyzer(
        ecosystem=args.ecosystem,
        use_ai=args.ai,
        llm_client=llm_client
    )
    
    # Analiz yap
    report = analyzer.analyze_package(args.package, args.version)
    
    if not report:
        logger.error("Analysis failed")
        return
    
    # False positive filtering
    if report.get('package_info', {}).get('path'):
        package_path = Path(report['package_info']['path'])
        fp_filter = FalsePositiveFilter()
        
        context = fp_filter.analyze_context(package_path)
        
        if report.get('ast_analysis', {}).get('dangerous_calls'):
            filtered = fp_filter.filter_findings(
                report['ast_analysis']['dangerous_calls'],
                context
            )
            report['filtered_findings'] = filtered
            logger.info(f"Filtered {filtered['filter_stats']['false_positive_count']} false positives")
    
    # Output
    if args.output:
        analyzer.save_report(report, args.output)
    
    print_final_verdict(report.get('final_verdict', {}))


def handle_compare(args):
    """Compare command handler"""
    logger.section(f"📊 COMPARING: {args.package} {args.old_version} vs {args.new_version}")
    
    llm_client = None
    if args.ai:
        # AI setup
        pass
    
    analyzer = SemanticAnalyzer(ecosystem=args.ecosystem, use_ai=args.ai, llm_client=llm_client)
    
    report = analyzer.compare_versions(args.package, args.old_version, args.new_version)
    
    if not report:
        logger.error("Comparison failed")
        return
    
    if args.output:
        analyzer.save_report(report, args.output)
    
    print_update_verdict(report.get('update_verdict', {}))


def handle_deep_scan(args):
    """Deep scan command handler"""
    logger.section(f"🔎 DEEP SCAN: {args.package}")
    
    # Transitive scanner
    scanner = TransitiveDependencyScanner(max_depth=args.max_depth)
    
    version = args.version or None
    report = scanner.scan_full_dependency_tree(args.package, version, args.ecosystem)
    
    if not report:
        logger.error("Deep scan failed")
        return
    
    # Summary yazdır
    summary = report.get('summary', {})
    logger.info(f"\n📦 Total packages scanned: {summary.get('total_packages', 0)}")
    logger.info(f"└─ Direct: {summary.get('direct_dependencies', 0)}")
    logger.info(f"└─ Transitive: {summary.get('transitive_dependencies', 0)}")
    logger.info(f"└─ Max depth: {summary.get('max_depth', 0)}")
    
    logger.info(f"\n⚠️  Risk breakdown:")
    logger.info(f"└─ High: {summary.get('high_risk_count', 0)}")
    logger.info(f"└─ Medium: {summary.get('medium_risk_count', 0)}")
    logger.info(f"└─ Low: {summary.get('low_risk_count', 0)}")
    
    # Recommendations
    for rec in report.get('recommendations', []):
        logger.info(rec)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        logger.success(f"Report saved to {args.output}")


def handle_evasion_check(args):
    """Evasion check command handler"""
    logger.section(f"🕵️  EVASION DETECTION: {args.path}")
    
    path = Path(args.path)
    if not path.exists():
        logger.error(f"Path not found: {path}")
        return
    
    detector = EvasionDetector()
    
    if path.is_dir():
        report = detector.analyze_directory(path)
    else:
        report = detector.analyze_file(path)
    
    if not report:
        logger.error("Evasion detection failed")
        return
    
    # Summary
    summary = report.get('summary', {})
    logger.info(f"\n🚨 Evasion Techniques Detected: {summary.get('total_techniques', 0)}")
    
    by_type = summary.get('by_type', {})
    for tech_type, count in by_type.items():
        logger.info(f"└─ {tech_type}: {count}")
    
    by_severity = summary.get('by_severity', {})
    logger.info(f"\n⚠️  Severity:")
    logger.info(f"└─ Critical: {by_severity.get('critical', 0)}")
    logger.info(f"└─ High: {by_severity.get('high', 0)}")
    logger.info(f"└─ Medium: {by_severity.get('medium', 0)}")
    
    if summary.get('is_highly_suspicious'):
        logger.warning("\n🚫 HIGHLY SUSPICIOUS - Advanced evasion techniques detected!")
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        logger.success(f"Report saved to {args.output}")


def print_final_verdict(verdict):
    """Final verdict'i yazdır"""
    if not verdict:
        return
    
    logger.section("FINAL VERDICT")
    
    print(f"""
╔════════════════════════════════════════════════════════════╗
║  Risk Level: {verdict.get('risk_level', 'UNKNOWN'):<45} ║
║  Risk Score: {verdict.get('total_score', 0)}/100{' ' * 38} ║
║  Malicious: {'YES' if verdict.get('is_flagged_malicious') else 'NO'}{' ' * 43} ║
╚════════════════════════════════════════════════════════════╝

{verdict.get('recommendation', '')}
    """)


def print_update_verdict(verdict):
    """Update verdict'i yazdır"""
    if not verdict:
        return
    
    logger.section("UPDATE VERDICT")
    
    print(f"""
╔════════════════════════════════════════════════════════════╗
║  Safe Update: {'YES' if verdict.get('is_safe_update') else 'NO'}{' ' * 42} ║
║  Risk Level: {verdict.get('risk_level', 'UNKNOWN'):<45} ║
║  High Risk Changes: {verdict.get('high_risk_changes', 0):<36} ║
╚════════════════════════════════════════════════════════════╝

{verdict.get('recommendation', '')}
    """)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.warning("\n\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
