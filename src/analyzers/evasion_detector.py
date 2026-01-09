"""
Evasion Detector
Polimorfik kodlama, time-based triggers, anti-debugging ve diğer evasion tekniklerini tespit eder
"""

import re
import ast
from pathlib import Path
from typing import Dict, List, Any, Set
from dataclasses import dataclass
from ..utils.logger import logger


@dataclass
class EvasionTechnique:
    """Tespit edilen evasion tekniği"""
    technique_type: str
    severity: str  # 'critical', 'high', 'medium'
    description: str
    file_path: str
    line_number: int
    code_snippet: str
    indicators: List[str]


class EvasionDetector:
    """Advanced evasion technique detector"""
    
    # Polimorfik kod pattern'leri
    POLYMORPHIC_PATTERNS = [
        # String building
        r'["\']\.join\(',  # ''.join(['a', 'b', 'c'])
        r'chr\(\d+\)\s*\+',  # chr(65) + chr(66)
        r'\\x[0-9a-fA-F]{2}',  # \x41\x42
        r'bytes\.fromhex',  # bytes.fromhex('414243')
        
        # Dynamic imports
        r'__import__\(',
        r'importlib\.import_module',
        
        # Reflection/introspection
        r'getattr\(.+?,\s*["\']__',  # getattr(obj, '__name__')
        r'setattr\(.+?,',
        r'globals\(\)\[',
        r'locals\(\)\[',
        
        # Code generation
        r'compile\(',
        r'exec\(',
        r'eval\(',
    ]
    
    # Time-based trigger pattern'leri
    TIME_BOMB_PATTERNS = [
        # Tarih kontrolü
        r'datetime\.(now|today)',
        r'time\.time\(\)',
        r'if.*?<.*?date',
        r'if.*?>.*?date',
        
        # Gecikme
        r'time\.sleep\(',
        r'asyncio\.sleep\(',
        
        # Saat kontrolü
        r'\.hour\s*[=><!]',
        r'\.day\s*[=><!]',
        r'\.month\s*[=><!]',
        
        # Timestamp karşılaştırma
        r'timestamp\s*[<>]',
        r'epoch\s*[<>]',
    ]
    
    # Anti-debugging pattern'leri
    ANTI_DEBUG_PATTERNS = [
        # Debugger detection
        r'sys\.gettrace',
        r'threading\.settrace',
        r'sys\.setprofile',
        
        # Process inspection
        r'psutil',
        r'/proc/self',
        r'IsDebuggerPresent',
        
        # Timing checks
        r'timeit',
        r'perf_counter',
        
        # Environment checks
        r'PYTHONBREAKPOINT',
        r'pdb',
        r'debugger',
    ]
    
    # Code obfuscation indicators
    OBFUSCATION_INDICATORS = [
        # Uzun hex/base64 strings
        r'["\'][0-9a-fA-F]{100,}["\']',
        r'["\'][A-Za-z0-9+/=]{100,}["\']',
        
        # Lambda abuse
        r'lambda.*?lambda.*?lambda',
        
        # Nested exec/eval
        r'exec\(.*?exec',
        r'eval\(.*?eval',
        
        # Variable name obfuscation
        r'\b[OO0][OO0][OO0]+\b',  # O00O0O gibi
        r'\b[lI1][lI1][lI1]+\b',  # l1lI1l gibi
        
        # Excessive encoding
        r'\.encode\(.*?\.encode',
        r'\.decode\(.*?\.decode',
    ]
    
    # Environment fingerprinting
    FINGERPRINT_PATTERNS = [
        # VM detection
        r'(vmware|virtualbox|qemu|kvm)',
        r'/sys/class/dmi',
        
        # Sandbox detection
        r'(sandbox|cuckoosandbox|anubis)',
        
        # OS fingerprinting
        r'platform\.system',
        r'os\.name',
        r'sys\.platform',
        
        # Hardware fingerprinting
        r'uuid\.getnode',
        r'mac.*?address',
    ]
    
    def __init__(self):
        self.detected_techniques: List[EvasionTechnique] = []
    
    def analyze_file(self, file_path: Path) -> Dict[str, Any]:
        """
        Tek bir dosyayı evasion teknikleri için analiz et
        
        Args:
            file_path: Analiz edilecek dosya
            
        Returns:
            Tespit edilen teknikler
        """
        self.detected_techniques = []
        
        if not file_path.exists():
            return {}
        
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            lines = content.splitlines()
            
            # Pattern-based detection
            self._detect_polymorphic_code(content, lines, str(file_path))
            self._detect_time_bombs(content, lines, str(file_path))
            self._detect_anti_debugging(content, lines, str(file_path))
            self._detect_obfuscation(content, lines, str(file_path))
            self._detect_fingerprinting(content, lines, str(file_path))
            
            # AST-based detection (Python)
            if file_path.suffix == '.py':
                self._detect_advanced_evasion_python(content, str(file_path))
            
            return self._generate_report()
        
        except Exception as e:
            logger.warning(f"Could not analyze {file_path} for evasion: {e}")
            return {}
    
    def analyze_directory(self, dir_path: Path) -> Dict[str, Any]:
        """
        Dizindeki tüm dosyaları analiz et
        
        Args:
            dir_path: Analiz edilecek dizin
            
        Returns:
            Toplu analiz sonuçları
        """
        logger.section("Evasion Technique Detection")
        
        self.detected_techniques = []
        
        # Dosyaları tara
        for file_path in dir_path.rglob('*.py'):
            if file_path.is_file():
                self.analyze_file(file_path)
        
        for file_path in dir_path.rglob('*.js'):
            if file_path.is_file():
                self._analyze_javascript_evasion(file_path)
        
        logger.info(f"Detected {len(self.detected_techniques)} evasion techniques")
        
        return self._generate_report()
    
    def _detect_polymorphic_code(self, content: str, lines: List[str], file_path: str) -> None:
        """Polimorfik kod pattern'lerini tespit et"""
        for i, line in enumerate(lines, 1):
            for pattern in self.POLYMORPHIC_PATTERNS:
                if re.search(pattern, line):
                    self.detected_techniques.append(EvasionTechnique(
                        technique_type='polymorphic_code',
                        severity='high',
                        description='Polymorphic code pattern detected',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        indicators=[pattern]
                    ))
    
    def _detect_time_bombs(self, content: str, lines: List[str], file_path: str) -> None:
        """Time-based trigger'ları tespit et"""
        for i, line in enumerate(lines, 1):
            for pattern in self.TIME_BOMB_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    self.detected_techniques.append(EvasionTechnique(
                        technique_type='time_bomb',
                        severity='critical',
                        description='Time-based trigger detected (potential logic bomb)',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        indicators=[pattern]
                    ))
    
    def _detect_anti_debugging(self, content: str, lines: List[str], file_path: str) -> None:
        """Anti-debugging pattern'lerini tespit et"""
        for i, line in enumerate(lines, 1):
            for pattern in self.ANTI_DEBUG_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    self.detected_techniques.append(EvasionTechnique(
                        technique_type='anti_debugging',
                        severity='high',
                        description='Anti-debugging technique detected',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        indicators=[pattern]
                    ))
    
    def _detect_obfuscation(self, content: str, lines: List[str], file_path: str) -> None:
        """Code obfuscation indicator'larını tespit et"""
        for i, line in enumerate(lines, 1):
            for pattern in self.OBFUSCATION_INDICATORS:
                if re.search(pattern, line):
                    self.detected_techniques.append(EvasionTechnique(
                        technique_type='code_obfuscation',
                        severity='critical',
                        description='Code obfuscation detected',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip()[:100],  # İlk 100 char
                        indicators=[pattern]
                    ))
    
    def _detect_fingerprinting(self, content: str, lines: List[str], file_path: str) -> None:
        """Environment fingerprinting tespit et"""
        for i, line in enumerate(lines, 1):
            for pattern in self.FINGERPRINT_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    self.detected_techniques.append(EvasionTechnique(
                        technique_type='environment_fingerprinting',
                        severity='medium',
                        description='Environment fingerprinting detected (potential sandbox evasion)',
                        file_path=file_path,
                        line_number=i,
                        code_snippet=line.strip(),
                        indicators=[pattern]
                    ))
    
    def _detect_advanced_evasion_python(self, content: str, file_path: str) -> None:
        """Python AST ile advanced evasion tespiti"""
        try:
            tree = ast.parse(content)
            
            # Dynamic attribute access chains
            for node in ast.walk(tree):
                # Nested getattr
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id == 'getattr':
                        # getattr içinde getattr
                        for arg in node.args:
                            if isinstance(arg, ast.Call):
                                if isinstance(arg.func, ast.Name) and arg.func.id == 'getattr':
                                    self.detected_techniques.append(EvasionTechnique(
                                        technique_type='nested_reflection',
                                        severity='high',
                                        description='Nested reflection detected (evasion technique)',
                                        file_path=file_path,
                                        line_number=node.lineno if hasattr(node, 'lineno') else 0,
                                        code_snippet=ast.unparse(node) if hasattr(ast, 'unparse') else '',
                                        indicators=['nested_getattr']
                                    ))
                
                # exec/eval ile string concatenation
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id in ['exec', 'eval']:
                        for arg in node.args:
                            if isinstance(arg, (ast.BinOp, ast.JoinedStr)):
                                self.detected_techniques.append(EvasionTechnique(
                                    technique_type='dynamic_code_execution',
                                    severity='critical',
                                    description='Dynamic code execution with string manipulation',
                                    file_path=file_path,
                                    line_number=node.lineno if hasattr(node, 'lineno') else 0,
                                    code_snippet=ast.unparse(node) if hasattr(ast, 'unparse') else '',
                                    indicators=['exec_with_concat']
                                ))
        
        except SyntaxError:
            pass
    
    def _analyze_javascript_evasion(self, file_path: Path) -> None:
        """JavaScript evasion tekniklerini analiz et"""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            lines = content.splitlines()
            
            # JavaScript-specific patterns
            js_evasion_patterns = [
                r'Function\(',  # Function constructor
                r'new\s+Function',
                r'eval\(',
                r'setTimeout\(.*?eval',
                r'setInterval\(.*?eval',
                r'\\u[0-9a-fA-F]{4}',  # Unicode escape
                r'String\.fromCharCode',
                r'atob\(',  # Base64 decode
                r'debugger;',  # Anti-debug
            ]
            
            for i, line in enumerate(lines, 1):
                for pattern in js_evasion_patterns:
                    if re.search(pattern, line):
                        self.detected_techniques.append(EvasionTechnique(
                            technique_type='javascript_evasion',
                            severity='high',
                            description=f'JavaScript evasion technique: {pattern}',
                            file_path=str(file_path),
                            line_number=i,
                            code_snippet=line.strip(),
                            indicators=[pattern]
                        ))
        
        except Exception:
            pass
    
    def _generate_report(self) -> Dict[str, Any]:
        """Evasion analiz raporunu oluştur"""
        # Technique type'a göre grupla
        technique_counts = {}
        for tech in self.detected_techniques:
            technique_counts[tech.technique_type] = technique_counts.get(tech.technique_type, 0) + 1
        
        # Severity'ye göre grupla
        severity_counts = {'critical': 0, 'high': 0, 'medium': 0}
        for tech in self.detected_techniques:
            severity_counts[tech.severity] += 1
        
        return {
            'summary': {
                'total_techniques': len(self.detected_techniques),
                'by_type': technique_counts,
                'by_severity': severity_counts,
                'has_evasion': len(self.detected_techniques) > 0,
                'is_highly_suspicious': severity_counts['critical'] > 0 or severity_counts['high'] > 2
            },
            'techniques': [self._technique_to_dict(t) for t in self.detected_techniques]
        }
    
    def _technique_to_dict(self, technique: EvasionTechnique) -> Dict[str, Any]:
        """EvasionTechnique'i dict'e çevir"""
        return {
            'type': technique.technique_type,
            'severity': technique.severity,
            'description': technique.description,
            'file_path': technique.file_path,
            'line_number': technique.line_number,
            'code_snippet': technique.code_snippet,
            'indicators': technique.indicators
        }
