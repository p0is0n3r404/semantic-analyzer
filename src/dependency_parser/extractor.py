"""
Extractor Module
İndirilen paketlerden kaynak kodları extract eden ve organize eden modül
"""

import os
from pathlib import Path
from typing import List, Dict, Set, Optional, Any


class Extractor:
    """Paket içeriklerini extract ve organize eden sınıf"""
    
    # Analiz edilecek dosya uzantıları
    PYTHON_EXTENSIONS = {'.py', '.pyx', '.pyi'}
    JAVASCRIPT_EXTENSIONS = {'.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs'}
    
    # İgnore edilecek dizinler
    IGNORE_DIRS = {
        '__pycache__', '.git', '.svn', '.hg', 'node_modules',
        '.pytest_cache', '.mypy_cache', '.tox', 'venv', 'env',
        'dist', 'build', '.egg-info', 'coverage', '.coverage',
        'htmlcov', '.idea', '.vscode', 'docs', 'tests', 'test',
        'examples', 'example', 'benchmarks', '__MACOSX'
    }
    
    # Ignore edilecek dosya pattern'leri
    IGNORE_FILES = {
        '.pyc', '.pyo', '.so', '.dll', '.dylib', '.exe',
        '.min.js', '.bundle.js', '.map'
    }
    
    def __init__(self, include_tests: bool = False, include_docs: bool = False):
        """
        Args:
            include_tests: Test dosyalarını dahil et
            include_docs: Dokümantasyon dosyalarını dahil et
        """
        self.include_tests = include_tests
        self.include_docs = include_docs
    
    def find_source_files(self, package_dir: Path, ecosystem: str = 'python') -> List[Path]:
        """
        Paket dizininden kaynak kod dosyalarını bul
        
        Args:
            package_dir: Paket dizini
            ecosystem: 'python' veya 'javascript'
            
        Returns:
            Kaynak dosya path'lerinin listesi
        """
        if ecosystem == 'python':
            extensions = self.PYTHON_EXTENSIONS
        elif ecosystem in ('javascript', 'npm', 'node'):
            extensions = self.JAVASCRIPT_EXTENSIONS
        else:
            extensions = self.PYTHON_EXTENSIONS | self.JAVASCRIPT_EXTENSIONS
        
        source_files = []
        
        for root, dirs, files in os.walk(package_dir):
            root_path = Path(root)
            
            # Ignore edilecek dizinleri filtrele
            dirs[:] = [d for d in dirs if not self._should_ignore_dir(d)]
            
            for file in files:
                file_path = root_path / file
                
                # Extension kontrolü
                if file_path.suffix not in extensions:
                    continue
                
                # Ignore edilecek dosyaları atla
                if self._should_ignore_file(file_path):
                    continue
                
                source_files.append(file_path)
        
        return source_files
    
    def _should_ignore_dir(self, dir_name: str) -> bool:
        """Dizinin ignore edilip edilmeyeceğini kontrol et"""
        # Test ve docs kontrolü
        if not self.include_tests and ('test' in dir_name.lower()):
            return True
        
        if not self.include_docs and ('doc' in dir_name.lower()):
            return True
        
        # Standart ignore listesi
        return dir_name in self.IGNORE_DIRS
    
    def _should_ignore_file(self, file_path: Path) -> bool:
        """Dosyanın ignore edilip edilmeyeceğini kontrol et"""
        file_name = file_path.name.lower()
        
        # Test dosyaları
        if not self.include_tests:
            if file_name.startswith('test_') or file_name.endswith('_test.py'):
                return True
            if file_name.endswith('.test.js') or file_name.endswith('.spec.js'):
                return True
        
        # Minified veya bundle dosyalar
        for pattern in self.IGNORE_FILES:
            if file_name.endswith(pattern):
                return True
        
        return False
    
    def get_file_tree(self, package_dir: Path, ecosystem: str = 'python') -> Dict[str, Any]:
        """
        Paket için dosya ağacı oluştur
        
        Args:
            package_dir: Paket dizini
            ecosystem: 'python' veya 'javascript'
            
        Returns:
            Dosya ağacı dictionary
        """
        source_files = self.find_source_files(package_dir, ecosystem)
        
        tree = {
            'root': str(package_dir),
            'total_files': len(source_files),
            'files': []
        }
        
        for file_path in source_files:
            rel_path = file_path.relative_to(package_dir)
            
            tree['files'].append({
                'path': str(file_path),
                'relative_path': str(rel_path),
                'size': file_path.stat().st_size,
                'extension': file_path.suffix
            })
        
        return tree
    
    def extract_package_structure(self, package_dir: Path) -> Dict[str, Any]:
        """
        Paketin yapısını analiz et
        
        Args:
            package_dir: Paket dizini
            
        Returns:
            Paket yapısı bilgileri
        """
        structure = {
            'root': str(package_dir),
            'python_files': [],
            'javascript_files': [],
            'config_files': [],
            'has_setup_py': False,
            'has_package_json': False,
            'has_requirements_txt': False,
        }
        
        # Python dosyalarını bul
        py_files = self.find_source_files(package_dir, 'python')
        structure['python_files'] = [str(f.relative_to(package_dir)) for f in py_files]
        
        # JavaScript dosyalarını bul
        js_files = self.find_source_files(package_dir, 'javascript')
        structure['javascript_files'] = [str(f.relative_to(package_dir)) for f in js_files]
        
        # Config dosyalarını kontrol et
        for root, dirs, files in os.walk(package_dir):
            root_path = Path(root)
            
            for file in files:
                if file == 'setup.py':
                    structure['has_setup_py'] = True
                    structure['config_files'].append(str((root_path / file).relative_to(package_dir)))
                elif file == 'package.json':
                    structure['has_package_json'] = True
                    structure['config_files'].append(str((root_path / file).relative_to(package_dir)))
                elif file == 'requirements.txt':
                    structure['has_requirements_txt'] = True
                    structure['config_files'].append(str((root_path / file).relative_to(package_dir)))
                elif file in ('pyproject.toml', 'setup.cfg', 'tox.ini', 'tsconfig.json', '.babelrc'):
                    structure['config_files'].append(str((root_path / file).relative_to(package_dir)))
        
        return structure
    
    def get_entry_points(self, package_dir: Path, ecosystem: str = 'python') -> List[Path]:
        """
        Paketin entry point dosyalarını bul
        
        Args:
            package_dir: Paket dizini
            ecosystem: 'python' veya 'javascript'
            
        Returns:
            Entry point dosya listesi
        """
        entry_points = []
        
        if ecosystem == 'python':
            # __init__.py, __main__.py, setup.py
            for pattern in ['*/__init__.py', '*/__main__.py', '*/setup.py']:
                entry_points.extend(package_dir.glob(pattern))
        
        elif ecosystem in ('javascript', 'npm', 'node'):
            # index.js, main.js, package.json'dan main field
            for pattern in ['*/index.js', '*/main.js', '*/index.ts']:
                entry_points.extend(package_dir.glob(pattern))
            
            # package.json'dan main field'ı oku
            pkg_json = package_dir / 'package' / 'package.json'
            if not pkg_json.exists():
                pkg_json = package_dir / 'package.json'
            
            if pkg_json.exists():
                try:
                    import json
                    with open(pkg_json, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        main_file = data.get('main', '')
                        if main_file:
                            main_path = package_dir / 'package' / main_file
                            if not main_path.exists():
                                main_path = package_dir / main_file
                            if main_path.exists():
                                entry_points.append(main_path)
                except:
                    pass
        
        return entry_points
    
    def cleanup_temp_files(self, temp_dir: Path) -> None:
        """
        Geçici dosyaları temizle
        
        Args:
            temp_dir: Temizlenecek dizin
        """
        import shutil
        
        if temp_dir.exists() and temp_dir.is_dir():
            try:
                shutil.rmtree(temp_dir)
            except OSError:
                pass
