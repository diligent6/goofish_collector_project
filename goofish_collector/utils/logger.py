import logging
import os
from pathlib import Path
from datetime import datetime

class Colors:
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    PURPLE = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    RESET = '\033[0m'
    
    THREAD_COLORS = [BLUE, GREEN, YELLOW, PURPLE, CYAN, RED]
    
    @staticmethod
    def get_thread_color(thread_id: int) -> str:
        return Colors.THREAD_COLORS[thread_id % len(Colors.THREAD_COLORS)]
    
    @staticmethod
    def thread_tag(thread_id: int) -> str:
        color = Colors.get_thread_color(thread_id)
        return f"{color}[线程{thread_id}]{Colors.RESET}"
    
    @staticmethod
    def progress_bar(progress: float, width: int = 20) -> str:
        filled = int(width * progress)
        bar = '█' * filled + '░' * (width - filled)
        return f"[{Colors.GREEN}{bar}{Colors.RESET}]"


class Logger:
    def __init__(self, name="goofish", log_level="INFO"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(log_level)
        self.filepath = ""
        self._use_color = True
        
        if self.logger.handlers:
            return
        
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
        
        log_dir = Path(__file__).resolve().parent.parent / "logs"
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"goofish_{datetime.now().strftime('%Y%m%d')}.log"
        self.filepath = str(log_file)
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
    
    def start(self):
        self.info("=" * 60)
        self.info("Goofish Collector 启动")
        self.info("=" * 60)
    
    def close(self):
        self.info("=" * 60)
        self.info("Goofish Collector 结束")
        self.info("=" * 60)
    
    def debug(self, message):
        self.logger.debug(message)
    
    def info(self, message):
        self.logger.info(message)
    
    def warning(self, message):
        self.logger.warning(f"{Colors.YELLOW}{message}{Colors.RESET}")
    
    def error(self, message):
        self.logger.error(f"{Colors.RED}{message}{Colors.RESET}")
    
    def critical(self, message):
        self.logger.critical(f"{Colors.RED}{message}{Colors.RESET}")
    
    def thread_info(self, thread_id: int, message: str):
        tag = Colors.thread_tag(thread_id)
        self.logger.info(f"  {tag} {message}")
    
    def progress_info(self, current: int, total: int, message: str = ""):
        if total == 0:
            percent = 0
        else:
            percent = current / total
        bar = Colors.progress_bar(percent)
        percent_str = f"{Colors.CYAN}{percent:6.1%}{Colors.RESET}"
        if message:
            self.logger.info(f"  {bar} {percent_str} | {message}")
        else:
            self.logger.info(f"  {bar} {percent_str}")


logger = Logger()


def get_logger(name="goofish"):
    return Logger(name)
