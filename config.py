"""
config.py
Konfigurasi global untuk aplikasi Premiere Marker Generator.
Semua pengaturan yang berkaitan dengan logging, direktori video, ukuran thumbnail,
pengaturan cache GPU, dan fitur GUI dikumpulkan di sini.
"""

# --------------------------
# Pengaturan Logging
# --------------------------
ENABLE_LOGGING = True
LOG_LEVEL = "DEBUG"  # Opsi: "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"

# --------------------------
# Pengaturan Thumbnail
# --------------------------
THUMBNAIL_WIDTH = 120
THUMBNAIL_HEIGHT = 68

# --------------------------
# Pengaturan GPU Cache
# --------------------------
GPU_CACHE_MAX_BYTES = 512 * 1024 * 1024  # 512 MB

# --------------------------
# Fitur Live Thumbnail di GUI
# --------------------------
LIVE_THUMBNAIL_ENABLED = True
