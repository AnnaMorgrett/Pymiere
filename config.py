"""
config.py
Global configuration for the Premiere Marker Generator application.
All settings related to logging, video directories, thumbnail sizes,
GPU cache settings, and GUI features are collected here.
"""

# --------------------------
# Logging Settings
# --------------------------
ENABLE_LOGGING = True
LOG_LEVEL = "DEBUG"  # Options: "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"

# --------------------------
# Thumbnail Settings
# --------------------------
THUMBNAIL_WIDTH = 120
THUMBNAIL_HEIGHT = 68

# --------------------------
# GPU Cache Settings
# --------------------------
GPU_CACHE_MAX_BYTES = 512 * 1024 * 1024  # 512 MB

# --------------------------
# Live Thumbnail Feature in GUI
# --------------------------
LIVE_THUMBNAIL_ENABLED = True
