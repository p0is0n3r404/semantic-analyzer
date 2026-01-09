"""
AST Analyzer
Kodun içindeki tehlikeli fonksiyon çağrılarını ve pattern'leri tespit eden statik analiz modülü
eval(), exec(), os.system(), socket(), fetch() gibi kritik fonksiyonları takip eder
"""

import ast
import re
from pathlib import Path
from typing import Dict, List, Any, Set, Optional
from dataclasses import dataclass, field
from ..utils.logger import logger


@dataclass
class DangerousCall:
    """Tehlikeli fonksiyon çağrısı"""
    function_name: str
    category: str  # 'eval', 'network', 'filesystem', 'process', 'crypto'
    severity: str  # 'critical', 'high', 'medium', 'low'
    file_path: str
    line_number: int
    code_context: str
    arguments: List[str] = field(default_factory=list)
    is_obfuscated: bool = False
    

@dataclass
class SecurityIssue:
    """Güvenlik sorunu"""
    issue_type: str
    severity: str
    description: str
    file_path: str
    line_number: int
    code_snippet: str
    recommendation: str = ""


class ASTAnalyzer:
    """AST tabanlı statik kod analizi"""
    
    # Kritik seviye: Kesinlikle zararlı olabilir
    CRITICAL_FUNCTIONS = {
        'python': {
            'eval', 'exec', '__import__', 'compile',
            'os.system', 'subprocess.call', 'subprocess.run', 'subprocess.Popen'
        },
        'javascript': {
            'eval', 'Function', 'setTimeout', 'setInterval',
            'child_process.exec', 'child_process.spawn'
        }
    }
    
    # Yüksek risk: Network/dosya işlemleri
    HIGH_RISK_PATTERNS = {
        'network': {
            'python': ['socket.socket', 'urllib.request', 'requests.get', 'requests.post', 'http.client'],
            'javascript': ['fetch', 'XMLHttpRequest', 'axios', 'http.request', 'https.request']
        },
        'filesystem': {
            'python': ['open', 'os.remove', 'os.unlink', 'shutil.rmtree', 'pathlib.Path.unlink'],
            'javascript': ['fs.readFile', 'fs.writeFile', 'fs.unlink', 'fs.rmdir']
        },
        'crypto': {
            'python': ['hashlib.md5', 'hashlib.sha', 'Crypto.Cipher', 'base64.b64encode'],
            'javascript': ['crypto.createCipher', 'crypto.createHash', 'btoa', 'atob']
        }
    }
    
    # Hassas veri pattern'leri
    SENSITIVE_PATTERNS = [
        r'password\s*=',
        r'api[_-]?key\s*=',
        r'secret\s*=',
        r'token\s*=',
        r'private[_-]?key',
        r'/etc/passwd',
        r'/etc/shadow',
        r'\.env',
        r'AWS_SECRET',
        r'GITHUB_TOKEN'
    ]
    
    # Obfuscation pattern'leri
    OBFUSCATION_PATTERNS = [
        r'chr\(\d+\)',  # chr(65) gibi
        r'\\x[0-9a-fA-F]{2}',  # \x41 gibi hex
        r'lambda\s+.*:\s*eval',  # lambda ile eval
        r'getattr\([^,]+,\s*["\']__',  # getattr ile private access
        r'__builtins__',
        r'exec\(.*\)',
        r'eval\(.*\)'
    ]
    
    def __init__(self, ecosystem: str = 'python'):
        """
        Args:
            ecosystem: 'python' veya 'javascript'
        """
        self.ecosystem = ecosystem
        self.dangerous_calls: List[DangerousCall] = []
        self.security_issues: List[SecurityIssue] = []
    
    def analyze_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Tek bir dosyayı analiz et
        
        Args:
            file_path: Analiz edilecek dosya
            
        Returns:
            Analiz sonuçları
        """
        self.dangerous_calls = []
        self.security_issues = []
        
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return {}
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            
            # Ecosystem'a göre analiz
            if self.ecosystem == 'python' and file_path.suffix == '.py':
                self._analyze_python_ast(content, str(file_path))
            elif self.ecosystem == 'javascript' and file_path.suffix in {'.js', '.jsx', '.ts', '.mjs'}:
                self._analyze_javascript_patterns(content, str(file_path))
            
            # Obfuscation kontrolü
            self._detect_obfuscation(content, str(file_path))
            
            # Hassas veri kontrolü
            self._detect_sensitive_data(content, str(file_path))
            
            return self._generate_report()
        
        except Exception as e:
            logger.error(f"Error analyzing {file_path}: {e}")
            return {}
    
    def analyze_directory(self, dir_path: Path) -> Dict[str, Any]:
        """
        Dizindeki tüm dosyaları analiz et
        
        Args:
            dir_path: Analiz edilecek dizin
            
        Returns:
            Toplu analiz sonuçları
        """
        logger.section(f"AST Analysis: {dir_path.name}")
        
        self.dangerous_calls = []
        self.security_issues = []
        
        # Dosya uzantılarını belirle
        if self.ecosystem == 'python':
            extensions = {'.py', '.pyw'}
        else:
            extensions = {'.js', '.jsx', '.ts', '.tsx', '.mjs'}
        
        # Dosyaları analiz et
        analyzed_files = 0
        for file_path in dir_path.rglob('*'):
            if file_path.is_file() and file_path.suffix in extensions:
                try:
                    content = file_path.read_text(encoding='utf-8', errors='ignore')
                    rel_path = str(file_path.relative_to(dir_path))
                    
                    if self.ecosystem == 'python':
                        self._analyze_python_ast(content, rel_path)
                    else:
                        self._analyze_javascript_patterns(content, rel_path)
                    
                    self._detect_obfuscation(content, rel_path)
                    self._detect_sensitive_data(content, rel_path)
                    
                    analyzed_files += 1
                except Exception as e:
                    logger.warning(f"Could not analyze {file_path}: {e}")
        
        logger.success(f"Analyzed {analyzed_files} files")
        
        return self._generate_report()
    
    def _analyze_python_ast(self, code: str, file_path: str) -> None:
        """Python AST analizi"""
        try:
            tree = ast.parse(code)
            source_lines = code.splitlines()
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    self._check_python_call(node, source_lines, file_path)
        
        except SyntaxError as e:
            # Syntax hatası da bir security issue olabilir
            issue = SecurityIssue(
                issue_type='syntax_error',
                severity='low',
                description=f'Syntax error in file: {str(e)}',
                file_path=file_path,
                line_number=e.lineno if hasattr(e, 'lineno') else 0,
                code_snippet=''
            )
            self.security_issues.append(issue)
    
    def _check_python_call(self, node: ast.Call, source_lines: List[str], file_path: str) -> None:
        """Python fonksiyon çağrısını kontrol et"""
        func_name = self._get_function_name(node.func)
        
        if not func_name:
            return
        
        # Kritik fonksiyon kontrolü
        if func_name in self.CRITICAL_FUNCTIONS['python']:
            # Argümanları çıkar
            args = []
            for arg in node.args:
                try:
                    args.append(ast.unparse(arg))
                except:
                    args.append('<complex>')
            
            # Code context al
            line_num = node.lineno if hasattr(node, 'lineno') else 0
            context = source_lines[line_num - 1] if 0 < line_num <= len(source_lines) else ''
            
            dangerous_call = DangerousCall(
                function_name=func_name,
                category='eval' if 'eval' in func_name or 'exec' in func_name else 'process',
                severity='critical',
                file_path=file_path,
                line_number=line_num,
                code_context=context.strip(),
                arguments=args
            )
            self.dangerous_calls.append(dangerous_call)
            
            # Security issue olarak da kaydet
            issue = SecurityIssue(
                issue_type='dangerous_function',
                severity='critical',
                description=f'Use of dangerous function: {func_name}',
                file_path=file_path,
                line_number=line_num,
                code_snippet=context.strip(),
                recommendation=f'Avoid using {func_name}. Consider safer alternatives.'
            )
            self.security_issues.append(issue)
        
        # High risk kategorileri
        for category, patterns in self.HIGH_RISK_PATTERNS.items():
            if func_name in patterns.get('python', []):
                line_num = node.lineno if hasattr(node, 'lineno') else 0
                context = source_lines[line_num - 1] if 0 < line_num <= len(source_lines) else ''
                
                dangerous_call = DangerousCall(
                    function_name=func_name,
                    category=category,
                    severity='high',
                    file_path=file_path,
                    line_number=line_num,
                    code_context=context.strip()
                )
                self.dangerous_calls.append(dangerous_call)
    
    def _get_function_name(self, node: ast.AST) -> Optional[str]:
        """AST node'undan fonksiyon adını çıkar"""
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            try:
                return ast.unparse(node)
            except:
                # Fallback
                parts = []
                current = node
                while isinstance(current, ast.Attribute):
                    parts.append(current.attr)
                    current = current.value
                if isinstance(current, ast.Name):
                    parts.append(current.id)
                return '.'.join(reversed(parts))
        return None
    
    def _analyze_javascript_patterns(self, code: str, file_path: str) -> None:
        """JavaScript için pattern-based analiz (AST yerine regex)"""
        lines = code.splitlines()
        
        # eval() kontrolü
        for i, line in enumerate(lines, 1):
            # eval kullanımı
            if re.search(r'\beval\s*\(', line):
                dangerous_call = DangerousCall(
                    function_name='eval',
                    category='eval',
                    severity='critical',
                    file_path=file_path,
                    line_number=i,
                    code_context=line.strip()
                )
                self.dangerous_calls.append(dangerous_call)
            
            # fetch kullanımı
            if re.search(r'\bfetch\s*\(', line):
                dangerous_call = DangerousCall(
                    function_name='fetch',
                    category='network',
                    severity='high',
                    file_path=file_path,
                    line_number=i,
                    code_context=line.strip()
                )
                self.dangerous_calls.append(dangerous_call)
            
            # child_process
            if 'child_process' in line or 'spawn' in line:
                dangerous_call = DangerousCall(
                    function_name='child_process',
                    category='process',
                    severity='critical',
                    file_path=file_path,
                    line_number=i,
                    code_context=line.strip()
                )
                self.dangerous_calls.append(dangerous_call)
    
    def _detect_obfuscation(self, code: str, file_path: str) -> None:
        """Obfuscation pattern'lerini tespit et"""
        lines = code.splitlines()
        
        for pattern in self.OBFUSCATION_PATTERNS:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line):
                    issue = SecurityIssue(
                        issue_type='obfuscation',
                        severity='high',
                        description=f'Potential code obfuscation detected: {pattern}',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        recommendation='Obfuscated code may hide malicious behavior'
                    )
                    self.security_issues.append(issue)
                    
                    # Dangerous call olarak da işaretle
                    for call in self.dangerous_calls:
                        if call.file_path == file_path and call.line_number == i:
                            call.is_obfuscated = True
    
    def _detect_sensitive_data(self, code: str, file_path: str) -> None:
        """Hassas veri pattern'lerini tespit et"""
        lines = code.splitlines()
        
        for pattern in self.SENSITIVE_PATTERNS:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line, re.IGNORECASE):
                    issue = SecurityIssue(
                        issue_type='sensitive_data',
                        severity='medium',
                        description=f'Potential sensitive data exposure: {pattern}',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        recommendation='Avoid hardcoding sensitive data in source code'
                    )
                    self.security_issues.append(issue)
    
    def _generate_report(self) -> Dict[str, Any]:
        """Analiz raporunu oluştur"""
        # Severity bazlı grupla
        severity_counts = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0
        }
        
        for call in self.dangerous_calls:
            severity_counts[call.severity] += 1
        
        for issue in self.security_issues:
            if issue.severity in severity_counts:
                severity_counts[issue.severity] += 1
        
        # Kategori bazlı grupla
        category_counts = {}
        for call in self.dangerous_calls:
            category_counts[call.category] = category_counts.get(call.category, 0) + 1
        
        return {
            'summary': {
                'total_dangerous_calls': len(self.dangerous_calls),
                'total_security_issues': len(self.security_issues),
                'severity_breakdown': severity_counts,
                'category_breakdown': category_counts,
                'has_obfuscation': any(call.is_obfuscated for call in self.dangerous_calls)
            },
            'dangerous_calls': [self._call_to_dict(c) for c in self.dangerous_calls],
            'security_issues': [self._issue_to_dict(i) for i in self.security_issues]
        }
    
    def _call_to_dict(self, call: DangerousCall) -> Dict[str, Any]:
        """DangerousCall'ı dict'e çevir"""
        return {
            'function_name': call.function_name,
            'category': call.category,
            'severity': call.severity,
            'file_path': call.file_path,
            'line_number': call.line_number,
            'code_context': call.code_context,
            'arguments': call.arguments,
            'is_obfuscated': call.is_obfuscated
        }
    
    def _issue_to_dict(self, issue: SecurityIssue) -> Dict[str, Any]:
        """SecurityIssue'yu dict'e çevir"""
        return {
            'issue_type': issue.issue_type,
            'severity': issue.severity,
            'description': issue.description,
            'file_path': issue.file_path,
            'line_number': issue.line_number,
            'code_snippet': issue.code_snippet,
            'recommendation': issue.recommendation
        }
