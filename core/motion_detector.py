import cv2
import numpy as np
from core.logger import logger
from typing import Tuple

class MotionDetector:
    """
    Motion detector using ORB + BFMatcher (GPU if available).
    """
    def __init__(self) -> None:
        self.use_gpu = False
        if cv2.cuda.getCudaEnabledDeviceCount() > 0:
            self.use_gpu = True
            logger.debug("CUDA-enabled GPU detected. Using GPU mode.")
            self.orb = cv2.cuda_ORB.create(nfeatures=500)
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
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.use_gpu:
            gpu_gray = cv2.cuda_GpuMat()
            gpu_gray.upload(gray)
            kp_gpu, des_gpu = self.orb.detectAndComputeAsync(gpu_gray, None)
            kp_cpu = self.orb.convert(kp_gpu)
            self.prev_kp = kp_cpu
            self.prev_des_gpu = des_gpu
        else:
            kp, des = self.orb_cpu.detectAndCompute(gray, None)
            self.prev_kp = kp
            self.prev_des = des

    def process_frame(self, frame: np.ndarray) -> Tuple[float, float]:
        dx, dy = 0, 0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.use_gpu:
            gpu_gray = cv2.cuda_GpuMat()
            gpu_gray.upload(gray)
            kp_gpu, des_gpu = self.orb.detectAndComputeAsync(gpu_gray, None)
            kp_cpu = self.orb.convert(kp_gpu)
            if self.prev_des_gpu is not None and not self.prev_des_gpu.empty() and not des_gpu.empty():
                matches = self.bf.match(self.prev_des_gpu, des_gpu)
                matches = sorted(matches, key=lambda m: m.distance)
                if len(matches) >= 10:
                    src_pts = np.float32([self.prev_kp[m.queryIdx].pt for m in matches]).reshape(-1,1,2)
                    dst_pts = np.float32([kp_cpu[m.trainIdx].pt for m in matches]).reshape(-1,1,2)
                    M, _ = cv2.estimateAffinePartial2D(src_pts, dst_pts)
                    if M is not None:
                        dx = M[0,2]
                        dy = M[1,2]
            self.prev_kp = kp_cpu
            self.prev_des_gpu = des_gpu
        else:
            kp, des = self.orb_cpu.detectAndCompute(gray, None)
            if self.prev_des is not None and des is not None and len(self.prev_des)>0 and len(des)>0:
                matches = self.bf_cpu.match(self.prev_des, des)
                matches = sorted(matches, key=lambda m: m.distance)
                if len(matches) >= 10:
                    src_pts = np.float32([self.prev_kp[m.queryIdx].pt for m in matches]).reshape(-1,1,2)
                    dst_pts = np.float32([kp[m.trainIdx].pt for m in matches]).reshape(-1,1,2)
                    M, _ = cv2.estimateAffinePartial2D(src_pts, dst_pts)
                    if M is not None:
                        dx = M[0,2]
                        dy = M[1,2]
            self.prev_kp = kp
            self.prev_des = des
        return dx, dy
