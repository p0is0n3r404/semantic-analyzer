"""
Diff Engine
İki farklı paket versiyonu arasındaki farkları analiz eden modül
Sadece satır bazlı diff değil, fonksiyonel blok bazlı analiz yapar
"""

import ast
import difflib
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from ..utils.logger import logger


@dataclass
class CodeChange:
    """Kod değişikliği"""
    file_path: str
    change_type: str  # 'added', 'removed', 'modified'
    old_content: Optional[str] = None
    new_content: Optional[str] = None
    line_start: int = 0
    line_end: int = 0
    block_type: Optional[str] = None  # 'function', 'class', 'import', 'other'
    block_name: Optional[str] = None
    risk_indicators: List[str] = None
    
    def __post_init__(self):
        if self.risk_indicators is None:
            self.risk_indicators = []


@dataclass
class FunctionChange:
    """Fonksiyon seviyesinde değişiklik"""
    function_name: str
    change_type: str  # 'added', 'removed', 'modified'
    file_path: str
    old_code: Optional[str] = None
    new_code: Optional[str] = None
    added_calls: List[str] = None  # Yeni eklenen fonksiyon çağrıları
    removed_calls: List[str] = None  # Kaldırılan fonksiyon çağrıları
    behavioral_changes: List[str] = None  # Davranışsal değişiklikler
    
    def __post_init__(self):
        if self.added_calls is None:
            self.added_calls = []
        if self.removed_calls is None:
            self.removed_calls = []
        if self.behavioral_changes is None:
            self.behavioral_changes = []


class DiffEngine:
    """İki paket versiyonu arasındaki farkları analiz eder"""
    
    # Kritik fonksiyon kategorileri
    DANGEROUS_PATTERNS = {
        'network': ['socket', 'urllib', 'requests', 'http', 'fetch', 'axios', 'XMLHttpRequest'],
        'filesystem': ['open', 'read', 'write', 'os.remove', 'shutil', 'fs.', 'readFile', 'writeFile'],
        'process': ['os.system', 'subprocess', 'exec', 'eval', 'child_process', 'spawn'],
        'crypto': ['hashlib', 'crypto', 'encrypt', 'decrypt', 'base64'],
        'sensitive': ['/etc/passwd', '/etc/shadow', 'password', 'token', 'secret', 'api_key']
    }
    
    def __init__(self):
        self.changes: List[CodeChange] = []
        self.function_changes: List[FunctionChange] = []
    
    def analyze_diff(self, old_version_path: Path, new_version_path: Path,
                    ecosystem: str = 'python') -> Dict[str, Any]:
        """
        İki versiyon arasındaki farkları analiz et
        
        Args:
            old_version_path: Eski versiyon dizini
            new_version_path: Yeni versiyon dizini
            ecosystem: 'python' veya 'javascript'
            
        Returns:
            Diff analiz sonuçları
        """
        logger.section(f"Diff Analysis: {old_version_path.name} -> {new_version_path.name}")
        
        self.changes = []
        self.function_changes = []
        
        # Dosya uzantılarını belirle
        extensions = {'.py', '.pyw'} if ecosystem == 'python' else {'.js', '.jsx', '.ts', '.mjs'}
        
        # Eski ve yeni dosyaları bul
        old_files = self._get_source_files(old_version_path, extensions)
        new_files = self._get_source_files(new_version_path, extensions)
        
        # Dosya diff'i
        added_files = new_files - old_files
        removed_files = old_files - new_files
        common_files = old_files & new_files
        
        logger.info(f"Added files: {len(added_files)}")
        logger.info(f"Removed files: {len(removed_files)}")
        logger.info(f"Modified/checked files: {len(common_files)}")
        
        # Yeni eklenen dosyalar
        for file_rel in added_files:
            new_file_path = new_version_path / file_rel
            if new_file_path.exists():
                content = new_file_path.read_text(encoding='utf-8', errors='ignore')
                change = CodeChange(
                    file_path=str(file_rel),
                    change_type='added',
                    new_content=content,
                    block_type='file'
                )
                change.risk_indicators = self._detect_risk_patterns(content)
                self.changes.append(change)
        
        # Silinen dosyalar
        for file_rel in removed_files:
            old_file_path = old_version_path / file_rel
            if old_file_path.exists():
                content = old_file_path.read_text(encoding='utf-8', errors='ignore')
                change = CodeChange(
                    file_path=str(file_rel),
                    change_type='removed',
                    old_content=content,
                    block_type='file'
                )
                self.changes.append(change)
        
        # Değişen dosyalar
        for file_rel in common_files:
            old_file_path = old_version_path / file_rel
            new_file_path = new_version_path / file_rel
            
            if old_file_path.exists() and new_file_path.exists():
                self._analyze_file_diff(old_file_path, new_file_path, file_rel, ecosystem)
        
        # Sonuçları derle
        result = {
            'summary': {
                'added_files': len(added_files),
                'removed_files': len(removed_files),
                'modified_files': len([c for c in self.changes if c.change_type == 'modified']),
                'total_changes': len(self.changes),
                'function_changes': len(self.function_changes),
                'high_risk_changes': len([c for c in self.changes if c.risk_indicators])
            },
            'changes': [self._change_to_dict(c) for c in self.changes],
            'function_changes': [self._func_change_to_dict(f) for f in self.function_changes],
            'risk_summary': self._generate_risk_summary()
        }
        
        logger.success(f"Diff analysis completed: {len(self.changes)} changes detected")
        
        return result
    
    def _analyze_file_diff(self, old_file: Path, new_file: Path, 
                          file_rel: Path, ecosystem: str) -> None:
        """Dosya seviyesinde diff analizi"""
        try:
            old_content = old_file.read_text(encoding='utf-8', errors='ignore')
            new_content = new_file.read_text(encoding='utf-8', errors='ignore')
            
            # İçerik aynıysa atla
            if old_content == new_content:
                return
            
            # Satır bazlı diff
            old_lines = old_content.splitlines()
            new_lines = new_content.splitlines()
            
            diff = difflib.unified_diff(old_lines, new_lines, lineterm='')
            diff_lines = list(diff)
            
            if not diff_lines:
                return
            
            # Dosya değişti
            change = CodeChange(
                file_path=str(file_rel),
                change_type='modified',
                old_content=old_content,
                new_content=new_content,
                block_type='file'
            )
            
            # Risk pattern'leri tespit et
            added_content = '\n'.join([line[1:] for line in diff_lines if line.startswith('+')])
            change.risk_indicators = self._detect_risk_patterns(added_content)
            
            self.changes.append(change)
            
            # Python için fonksiyon seviyesinde analiz
            if ecosystem == 'python' and file_rel.suffix == '.py':
                self._analyze_python_functions(old_content, new_content, str(file_rel))
            
        except Exception as e:
            logger.warning(f"Could not analyze {file_rel}: {e}")
    
    def _analyze_python_functions(self, old_code: str, new_code: str, file_path: str) -> None:
        """Python fonksiyonlarını karşılaştır"""
        try:
            old_tree = ast.parse(old_code)
            new_tree = ast.parse(new_code)
            
            old_functions = self._extract_functions(old_tree, old_code)
            new_functions = self._extract_functions(new_tree, new_code)
            
            old_func_names = set(old_functions.keys())
            new_func_names = set(new_functions.keys())
            
            # Yeni fonksiyonlar
            for func_name in new_func_names - old_func_names:
                func_code = new_functions[func_name]
                func_change = FunctionChange(
                    function_name=func_name,
                    change_type='added',
                    file_path=file_path,
                    new_code=func_code
                )
                func_change.added_calls = self._extract_function_calls(func_code)
                func_change.behavioral_changes = self._analyze_function_behavior(func_code)
                self.function_changes.append(func_change)
            
            # Silinen fonksiyonlar
            for func_name in old_func_names - new_func_names:
                func_code = old_functions[func_name]
                func_change = FunctionChange(
                    function_name=func_name,
                    change_type='removed',
                    file_path=file_path,
                    old_code=func_code
                )
                self.function_changes.append(func_change)
            
            # Değişen fonksiyonlar
            for func_name in old_func_names & new_func_names:
                old_code = old_functions[func_name]
                new_code_func = new_functions[func_name]
                
                if old_code != new_code_func:
                    old_calls = set(self._extract_function_calls(old_code))
                    new_calls = set(self._extract_function_calls(new_code_func))
                    
                    func_change = FunctionChange(
                        function_name=func_name,
                        change_type='modified',
                        file_path=file_path,
                        old_code=old_code,
                        new_code=new_code_func
                    )
                    func_change.added_calls = list(new_calls - old_calls)
                    func_change.removed_calls = list(old_calls - new_calls)
                    func_change.behavioral_changes = self._analyze_function_behavior(new_code_func)
                    
                    self.function_changes.append(func_change)
        
        except SyntaxError:
            # Syntax hatası varsa satır bazlı analiz yap
            pass
    
    def _extract_functions(self, tree: ast.AST, source_code: str) -> Dict[str, str]:
        """AST'den fonksiyonları çıkar"""
        functions = {}
        source_lines = source_code.splitlines()
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_name = node.name
                # Fonksiyon kodunu çıkar
                if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
                    func_lines = source_lines[node.lineno - 1:node.end_lineno]
                    functions[func_name] = '\n'.join(func_lines)
        
        return functions
    
    def _extract_function_calls(self, code: str) -> List[str]:
        """Kod içindeki fonksiyon çağrılarını çıkar"""
        calls = []
        
        try:
            tree = ast.parse(code)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    # Fonksiyon adını al
                    if isinstance(node.func, ast.Name):
                        calls.append(node.func.id)
                    elif isinstance(node.func, ast.Attribute):
                        # module.function formatı
                        calls.append(ast.unparse(node.func))
        except:
            pass
        
        return calls
    
    def _analyze_function_behavior(self, code: str) -> List[str]:
        """Fonksiyonun davranışsal özelliklerini analiz et"""
        behaviors = []
        
        # Network işlemleri
        if any(pattern in code for pattern in self.DANGEROUS_PATTERNS['network']):
            behaviors.append('network_access')
        
        # Dosya işlemleri
        if any(pattern in code for pattern in self.DANGEROUS_PATTERNS['filesystem']):
            behaviors.append('filesystem_access')
        
        # Process işlemleri
        if any(pattern in code for pattern in self.DANGEROUS_PATTERNS['process']):
            behaviors.append('process_execution')
        
        # Crypto işlemleri
        if any(pattern in code for pattern in self.DANGEROUS_PATTERNS['crypto']):
            behaviors.append('cryptographic_operation')
        
        return behaviors
    
    def _get_source_files(self, path: Path, extensions: set) -> set:
        """Kaynak dosyalarını bul"""
        files = set()
        
        if not path.exists():
            return files
        
        for file_path in path.rglob('*'):
            if file_path.is_file() and file_path.suffix in extensions:
                try:
                    rel_path = file_path.relative_to(path)
                    files.add(rel_path)
                except ValueError:
                    pass
        
        return files
    
    def _detect_risk_patterns(self, content: str) -> List[str]:
        """Kod içinde risk pattern'leri tespit et"""
        risks = []
        
        for category, patterns in self.DANGEROUS_PATTERNS.items():
            for pattern in patterns:
                if pattern in content:
                    risks.append(f"{category}:{pattern}")
        
        return risks
    
    def _generate_risk_summary(self) -> Dict[str, int]:
        """Risk özeti oluştur"""
        summary = {
            'network': 0,
            'filesystem': 0,
            'process': 0,
            'crypto': 0,
            'sensitive': 0
        }
        
        for change in self.changes:
            for risk in change.risk_indicators:
                category = risk.split(':')[0]
                if category in summary:
                    summary[category] += 1
        
        return summary
    
    def _change_to_dict(self, change: CodeChange) -> Dict[str, Any]:
        """CodeChange'i dict'e çevir"""
        return {
            'file_path': change.file_path,
            'change_type': change.change_type,
            'block_type': change.block_type,
            'block_name': change.block_name,
            'risk_indicators': change.risk_indicators,
            'has_old_content': change.old_content is not None,
            'has_new_content': change.new_content is not None
        }
    
    def _func_change_to_dict(self, func_change: FunctionChange) -> Dict[str, Any]:
        """FunctionChange'i dict'e çevir"""
        return {
            'function_name': func_change.function_name,
            'change_type': func_change.change_type,
            'file_path': func_change.file_path,
            'added_calls': func_change.added_calls,
            'removed_calls': func_change.removed_calls,
            'behavioral_changes': func_change.behavioral_changes
        }
