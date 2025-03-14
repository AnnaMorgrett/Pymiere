from PySide6.QtCore import QObject, Signal
from core.logger import logger


class VideoPlaylist(QObject):
    # Sinyal mengirimkan path video yang aktif beserta indeksnya
    currentVideoChanged = Signal(str, int)

    def __init__(self, videos=None):
        super().__init__()
        self.videos = videos if videos is not None else []
        self.currentIndex = 0

    def setVideos(self, videos):
        self.videos = videos
        self.currentIndex = 0
        if self.videos:
            logger.debug(
                f"[Playlist] setVideos: {len(self.videos)} video(s). Current index=0"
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
            logger.debug(f"[Playlist] nextVideo: new index={self.currentIndex}")
            self.currentVideoChanged.emit(self.getCurrentVideo(), self.currentIndex)
        else:
            logger.debug("[Playlist] nextVideo: no videos.")

    def previousVideo(self):
        if self.videos:
            self.currentIndex = (self.currentIndex - 1) % len(self.videos)
            logger.debug(f"[Playlist] previousVideo: new index={self.currentIndex}")
            self.currentVideoChanged.emit(self.getCurrentVideo(), self.currentIndex)
        else:
            logger.debug("[Playlist] previousVideo: no videos.")

    def setCurrentIndex(self, index):
        if 0 <= index < len(self.videos):
            self.currentIndex = index
            logger.debug(f"[Playlist] setCurrentIndex: {index}")
            self.currentVideoChanged.emit(self.getCurrentVideo(), self.currentIndex)
        else:
            logger.debug(f"[Playlist] setCurrentIndex: invalid index {index}.")

    def getVideos(self):
        return self.videos
