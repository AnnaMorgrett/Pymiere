import logging
import os
from config import ENABLE_LOGGING  # Import configuration

LOG_FILE = os.path.join(os.path.dirname(__file__), "pymiere_debug.log")


class ThrottleFilter(logging.Filter):
    def __init__(self, interval: float = 3.0):
        super().__init__()
        self.interval = interval
        self.last_log = {}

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

logger = logging.getLogger("PremiereMarker")
for handler in logger.handlers:
    handler.addFilter(ThrottleFilter(3.0))

# Set logger according to ENABLE_LOGGING
logger.disabled = not ENABLE_LOGGING
logger.debug("Logger initialized with level DEBUG.")
