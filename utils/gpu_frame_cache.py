# utils/gpu_frame_cache.py


class GPUFrameCache:
    def __init__(self, max_bytes=None):
        if max_bytes is None:
            from config import GPU_CACHE_MAX_BYTES

            max_bytes = GPU_CACHE_MAX_BYTES
        self.cache = {}
        self.order = []
        self.max_bytes = max_bytes
        self.current_bytes = 0

    def add_frame(self, key, frame_cp):
        frame_bytes = frame_cp.nbytes
        # Jika cache melebihi kapasitas, buang data paling lama
        while self.current_bytes + frame_bytes > self.max_bytes and self.order:
            oldest_key = self.order.pop(0)
            removed = self.cache.pop(oldest_key)
            self.current_bytes -= removed.nbytes

        self.cache[key] = frame_cp
        self.order.append(key)
        self.current_bytes += frame_bytes

    def get_frame(self, key):
        if key in self.cache:
            # Memperbarui urutan (key terbaru dipindah ke akhir)
            self.order.remove(key)
            self.order.append(key)
            return self.cache[key]
        return None

    def clear(self):
        self.cache.clear()
        self.order.clear()
        self.current_bytes = 0
