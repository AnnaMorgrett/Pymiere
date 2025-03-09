import cupy as cp

class GPUFrameCache:
    def __init__(self, max_bytes=500 * 1024 * 1024):
        """
        max_bytes: batas maksimum cache dalam byte (default 500 MB)
        """
        self.cache = {}      # Dictionary: key -> Cupy array
        self.order = []      # List untuk urutan LRU (Least Recently Used)
        self.max_bytes = max_bytes
        self.current_bytes = 0

    def add_frame(self, key, frame_cp):
        frame_bytes = frame_cp.nbytes
        # Hapus frame tertua sampai ada ruang untuk frame baru
        while self.current_bytes + frame_bytes > self.max_bytes and self.order:
            oldest_key = self.order.pop(0)
            removed = self.cache.pop(oldest_key)
            self.current_bytes -= removed.nbytes
        self.cache[key] = frame_cp
        self.order.append(key)
        self.current_bytes += frame_bytes

    def get_frame(self, key):
        if key in self.cache:
            # Update urutan LRU: hapus key lalu tambahkan di akhir
            self.order.remove(key)
            self.order.append(key)
            return self.cache[key]
        return None

    def clear(self):
        self.cache.clear()
        self.order.clear()
        self.current_bytes = 0
