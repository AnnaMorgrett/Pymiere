import logging
import os
import time

LOG_FILE = "pymiere_debug.log"

class ThrottleFilter(logging.Filter):
    """
    Logging filter to throttle repetitive log messages.
    """
    def __init__(self, interval: float = 3.0) -> None:
        super().__init__()
        self.interval = interval
        self.last_log: dict = {}

    def filter(self, record: logging.LogRecord) -> bool:
        key = (record.name, record.levelname)
        current_time = record.created
        last_time = self.last_log.get(key, 0)
        if current_time - last_time >= self.interval:
            self.last_log[key] = current_time
            return True
        return False

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8"),
    ],
)

logger = logging.getLogger("Pymiere")

# Add the throttle filter to each logger handler
for handler in logger.handlers:
    handler.addFilter(ThrottleFilter(3.0))
