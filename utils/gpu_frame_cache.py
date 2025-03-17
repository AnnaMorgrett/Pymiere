import cupy as cp
from collections import OrderedDict
from core.logger import logger


class GPUFrameCache:
    """
    A simple GPU frame cache implemented as a Least Recently Used (LRU) cache.
    It stores frames as CuPy arrays and limits total memory usage to max_bytes.
    High-frequency debug logs have been removed to reduce log spam.
    """

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self.cache = OrderedDict()
        self.current_bytes = 0
        # Removed verbose logging here

    def get_frame(self, key):
        """
        Retrieve a cached frame by key.
        """
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]["frame"]
        return None

    def add_frame(self, key, frame: cp.ndarray):
        """
        Add a new frame to the cache. Evict older entries if necessary.
        """
        # Estimate the size in bytes of the frame
        frame_bytes = frame.nbytes
        # Evict oldest frames until there's enough space.
        while self.current_bytes + frame_bytes > self.max_bytes and self.cache:
            oldest_key, oldest_item = self.cache.popitem(last=False)
            self.current_bytes -= oldest_item["bytes"]
        self.cache[key] = {"frame": frame, "bytes": frame_bytes}
        self.current_bytes += frame_bytes
