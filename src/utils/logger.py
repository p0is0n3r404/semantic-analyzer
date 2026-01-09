"""
Logger Module
Renkli ve formatlanmış konsol çıktısı için logger
"""

import logging
import sys
from colorama import Fore, Back, Style, init
from datetime import datetime

# Colorama'yı initialize et (Windows için gerekli)
init(autoreset=True)


class ColoredFormatter(logging.Formatter):
    """Renkli log formatı"""
    
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.GREEN,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Back.WHITE + Style.BRIGHT,
    }
    
    ICONS = {
        'DEBUG': '🔍',
        'INFO': '✓',
        'WARNING': '⚠',
        'ERROR': '✗',
        'CRITICAL': '🔥',
    }
    
    def format(self, record):
        # Log seviyesine göre renk ve ikon seç
        color = self.COLORS.get(record.levelname, Fore.WHITE)
        icon = self.ICONS.get(record.levelname, '•')
        
        # Timestamp
        timestamp = datetime.fromtimestamp(record.created).strftime('%H:%M:%S')
        
        # Formatlanmış mesaj
        log_message = f"{Fore.WHITE}[{timestamp}]{Style.RESET_ALL} {color}{icon} {record.levelname:<8}{Style.RESET_ALL} {record.getMessage()}"
        
        # Exception varsa ekle
        if record.exc_info:
            log_message += '\n' + self.formatException(record.exc_info)
        
        return log_message


class Logger:
    """Merkezi logger sınıfı"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Logger, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self.logger = logging.getLogger('SemanticAnalyzer')
        self.logger.setLevel(logging.DEBUG)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(ColoredFormatter())
        
        # File handler (dosyaya renksiz log)
        file_handler = logging.FileHandler('semantic_analyzer.log', encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        
        # Handler'ları ekle
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
    
    def debug(self, message):
        """Debug seviyesi log"""
        self.logger.debug(message)
    
    def info(self, message):
        """Info seviyesi log"""
        self.logger.info(message)
    
    def warning(self, message):
        """Warning seviyesi log"""
        self.logger.warning(message)
    
    def error(self, message):
        """Error seviyesi log"""
        self.logger.error(message)
    
    def critical(self, message):
        """Critical seviyesi log"""
        self.logger.critical(message)
    
    def success(self, message):
        """Success mesajı (info seviyesi, yeşil)"""
        self.logger.info(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")
    
    def section(self, title):
        """Bölüm başlığı"""
        separator = "=" * 50
        self.logger.info(f"\n{Fore.CYAN}{separator}")
        self.logger.info(f"{Fore.CYAN}{title.upper()}")
        self.logger.info(f"{Fore.CYAN}{separator}{Style.RESET_ALL}\n")
    
    def set_level(self, level):
        """Log seviyesini ayarla"""
        self.logger.setLevel(level)


# Global logger instance
logger = Logger()
