from PySide6.QtCore import QObject, Signal
from core.logger import logger


class VideoPlaylist(QObject):
    currentVideoChanged = Signal(str, int)

    def __init__(self, videos=None):
        super().__init__()
        self.videos = videos if videos else []
        self.currentIndex = 0

    def setVideos(self, videos):
        self.videos = videos
        self.currentIndex = 0
        if self.videos:
            logger.debug(
                f"[Playlist] setVideos: {len(self.videos)} video(s). Current=0"
            )
            self.currentVideoChanged.emit(self.getCurrentVideo(), self.currentIndex)
        else:
            logger.debug("[Playlist] setVideos: empty list.")

    def getCurrentVideo(self):
        if self.videos and 0 <= self.currentIndex < len(self.videos):
            return self.videos[self.currentIndex]
        return None

    def nextVideo(self):
        if self.videos:
            self.currentIndex = (self.currentIndex + 1) % len(self.videos)
            logger.debug(f"[Playlist] nextVideo: index={self.currentIndex}")
            self.currentVideoChanged.emit(self.getCurrentVideo(), self.currentIndex)
        else:
            logger.debug("[Playlist] nextVideo: no videos.")
