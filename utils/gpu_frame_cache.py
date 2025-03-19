import cupy as cp
from collections import OrderedDict


class GPUFrameCache:
    """
    A simple LRU cache for GPU frames using CuPy arrays.
    """

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self.current_bytes = 0
        self.cache = OrderedDict()

    def get_frame(self, key):
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]["frame"]
        return None

    def add_frame(self, key, frame: cp.ndarray):
        frame_bytes = frame.nbytes
        while self.current_bytes + frame_bytes > self.max_bytes and self.cache:
            oldest_key, oldest_item = self.cache.popitem(last=False)
            self.current_bytes -= oldest_item["bytes"]
        self.cache[key] = {"frame": frame, "bytes": frame_bytes}
        self.current_bytes += frame_bytes
