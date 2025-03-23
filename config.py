"""
config.py
Global configuration for the Premiere Marker Generator application.
All settings related to logging, thumbnail sizes, GPU cache, and GUI features.
"""

# --------------------------
# Logging Settings
# --------------------------
ENABLE_LOGGING = True
LOG_LEVEL = "DEBUG"  # "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"

# --------------------------
# Thumbnail Settings
# --------------------------
THUMBNAIL_WIDTH = 120
THUMBNAIL_HEIGHT = 68

# --------------------------
# GPU Cache Settings
# --------------------------
GPU_CACHE_MAX_BYTES = 1024 * 1024 * 1024  # 1024 MB

# --------------------------
# Live Thumbnail Feature in GUI
# --------------------------
LIVE_THUMBNAIL_ENABLED = True
