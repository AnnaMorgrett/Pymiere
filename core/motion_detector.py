import cv2
import numpy as np
from core.logger import logger
from typing import Tuple

def resize_with_aspect_ratio(frame: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    """
    Resize the frame while maintaining the aspect ratio.
    (Used internally for certain tasks, not for playback.)
    """
    (h, w) = frame.shape[:2]
    scale = min(target_w / w, target_h / h)
    new_w, new_h = int(w * scale), int(h * scale)
    resized = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((target_h, target_w, 3), dtype=np.uint8)
    x_offset = (target_w - new_w) // 2
    y_offset = (target_h - new_h) // 2
    canvas[y_offset: y_offset + new_h, x_offset: x_offset + new_w] = resized
    return canvas

class MotionDetector:
    """
    Motion detector using ORB + BFMatcher with GPU acceleration if available.
    This is used in background workers to analyze the video for camera movement.
    """
    def __init__(self) -> None:
        self.use_gpu = False
        if cv2.cuda.getCudaEnabledDeviceCount() > 0:
            self.use_gpu = True
            logger.debug("CUDA-enabled GPU detected. Using GPU mode.")
            self.orb = cv2.cuda_ORB.create(
                nfeatures=500,
                scaleFactor=1.2,
                nlevels=8,
                edgeThreshold=31,
                firstLevel=0,
                WTA_K=2,
                scoreType=cv2.ORB_HARRIS_SCORE,
                patchSize=31,
                fastThreshold=20,
            )
            self.bf = cv2.cuda.DescriptorMatcher_createBFMatcher(cv2.NORM_HAMMING)
            self.prev_kp = None
            self.prev_des_gpu = None
        else:
            logger.warning("No CUDA devices found! Falling back to CPU mode.")
            self.orb_cpu = cv2.ORB_create(nfeatures=500)
            self.bf_cpu = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            self.prev_kp = None
            self.prev_des = None

    def initialize(self, frame: np.ndarray) -> None:
        """
        Initialize the detector with the first frame.
        """
        logger.debug("Initializing MotionDetector with the first frame.")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.use_gpu:
            gpu_gray = cv2.cuda_GpuMat()
            gpu_gray.upload(gray)
            stream = cv2.cuda_Stream()
            kp_gpu, des_gpu = self.orb.detectAndComputeAsync(gpu_gray, None, stream=stream)
            stream.waitForCompletion()
            kp_cpu = self.orb.convert(kp_gpu)
            self.prev_kp = kp_cpu
            self.prev_des_gpu = des_gpu
        else:
            kp, des = self.orb_cpu.detectAndCompute(gray, None)
            self.prev_kp = kp
            self.prev_des = des

    def process_frame(self, frame: np.ndarray) -> Tuple[float, float]:
        """
        Process a frame to detect motion. Returns (dx, dy) for camera movement.
        """
        dx, dy = 0, 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if self.use_gpu:
            gpu_gray = cv2.cuda_GpuMat()
            gpu_gray.upload(gray)
            stream = cv2.cuda_Stream()
            kp_gpu, des_gpu = self.orb.detectAndComputeAsync(gpu_gray, None, stream=stream)
            stream.waitForCompletion()
            kp_cpu = self.orb.convert(kp_gpu)
            if (
                self.prev_des_gpu is not None
                and not self.prev_des_gpu.empty()
                and not des_gpu.empty()
            ):
                matches = self.bf.match(self.prev_des_gpu, des_gpu)
                matches = sorted(matches, key=lambda m: m.distance)
                if len(matches) >= 10:
                    src_pts = np.float32([self.prev_kp[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                    dst_pts = np.float32([kp_cpu[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                    M, _ = cv2.estimateAffinePartial2D(src_pts, dst_pts)
                    if M is not None:
                        dx = M[0, 2]
                        dy = M[1, 2]

            self.prev_kp = kp_cpu
            self.prev_des_gpu = des_gpu

        else:
            kp, des = self.orb_cpu.detectAndCompute(gray, None)
            if (
                self.prev_des is not None
                and des is not None
                and len(self.prev_des) > 0
                and len(des) > 0
            ):
                matches = self.bf_cpu.match(self.prev_des, des)
                matches = sorted(matches, key=lambda m: m.distance)
                if len(matches) >= 10:
                    src_pts = np.float32([self.prev_kp[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                    dst_pts = np.float32([kp[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                    M, _ = cv2.estimateAffinePartial2D(src_pts, dst_pts)
                    if M is not None:
                        dx = M[0, 2]
                        dy = M[1, 2]
            self.prev_kp = kp
            self.prev_des = des

        return dx, dy
