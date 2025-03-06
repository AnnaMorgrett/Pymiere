import cv2
import numpy as np
from core.logger import logger

class MotionDetector:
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

    def initialize(self, frame):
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

    def process_frame(self, frame):
        """
        Proses setiap frame untuk mendeteksi gerakan global kamera.
        Langkah-langkah:
         1. Ubah frame ke grayscale.
         2. Ekstrak fitur dan deskriptor menggunakan ORB (CPU/GPU).
         3. Cocokkan fitur antara frame sebelumnya dan frame saat ini menggunakan BFMatcher.
         4. Gunakan cv2.estimateAffinePartial2D dengan RANSAC untuk menghitung transformasi affine.
         5. Dari inlier matches, hitung perbedaan posisi (dx, dy) per pasangan, lalu ambil median.
         
        Mengembalikan:
            dx, dy : nilai median pergeseran horizontal dan vertikal yang mewakili gerakan global.
        """
        dx, dy = 0.0, 0.0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if self.use_gpu:
            gpu_gray = cv2.cuda_GpuMat()
            gpu_gray.upload(gray)
            kp_gpu, des_gpu = self.orb.detectAndComputeAsync(gpu_gray, None)
            kp_cpu = self.orb.convert(kp_gpu)
            if self.prev_des_gpu is not None and not self.prev_des_gpu.empty() and not des_gpu.empty():
                matches = self.bf.match(self.prev_des_gpu, des_gpu)
                if len(matches) >= 10:
                    pts_prev = np.float32([self.prev_kp[m.queryIdx].pt for m in matches])
                    pts_curr = np.float32([kp_cpu[m.trainIdx].pt for m in matches])
                    M, inliers = cv2.estimateAffinePartial2D(pts_prev, pts_curr, method=cv2.RANSAC)
                    if M is not None and inliers is not None:
                        inlier_mask = inliers.ravel().astype(bool)
                        if np.sum(inlier_mask) > 0:
                            translations = pts_curr[inlier_mask] - pts_prev[inlier_mask]
                            dx = float(np.median(translations[:, 0]))
                            dy = float(np.median(translations[:, 1]))
            self.prev_kp = kp_cpu
            self.prev_des_gpu = des_gpu
        else:
            kp, des = self.orb_cpu.detectAndCompute(gray, None)
            if self.prev_des is not None and des is not None and len(self.prev_des) > 0 and len(des) > 0:
                matches = self.bf_cpu.match(self.prev_des, des)
                if len(matches) >= 10:
                    pts_prev = np.float32([self.prev_kp[m.queryIdx].pt for m in matches])
                    pts_curr = np.float32([kp[m.trainIdx].pt for m in matches])
                    M, inliers = cv2.estimateAffinePartial2D(pts_prev, pts_curr, method=cv2.RANSAC)
                    if M is not None and inliers is not None:
                        inlier_mask = inliers.ravel().astype(bool)
                        if np.sum(inlier_mask) > 0:
                            translations = pts_curr[inlier_mask] - pts_prev[inlier_mask]
                            dx = float(np.median(translations[:, 0]))
                            dy = float(np.median(translations[:, 1]))
            self.prev_kp = kp
            self.prev_des = des
        return dx, dy
