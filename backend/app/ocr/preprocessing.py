import cv2
import numpy as np
from PIL import Image
import os

class ImagePreprocessor:
    @staticmethod
    def analyze_image_quality(img: np.ndarray) -> dict:
        """
        Analyzes image quality metrics (resolution, brightness, contrast, blur score)
        to dynamically guide OpenCV preprocessing decisions.
        """
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()

        h, w = gray.shape[:2]
        mean_brightness = float(np.mean(gray))
        std_contrast = float(np.std(gray))
        
        # Blur score via Laplacian variance
        blur_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        return {
            "height": h,
            "width": w,
            "brightness": mean_brightness,
            "contrast": std_contrast,
            "blur_score": blur_var,
            "is_dark": mean_brightness < 95.0,
            "is_bright": mean_brightness > 210.0,
            "is_low_contrast": std_contrast < 40.0,
            "is_blurry": blur_var < 80.0,
            "is_small": max(h, w) < 1000,
            "is_oversized": max(h, w) > 2600
        }

    @staticmethod
    def process_image(
        image_path: str,
        output_path: str,
        auto_enhance: bool = True,
        grayscale: bool = True,
        denoise: bool = True,
        contrast: bool = True,
        threshold: bool = False,
        deskew: bool = True,
        sharpen: bool = True
    ) -> str:
        """
        Applies adaptive OpenCV image preprocessing pipeline tailored for handwritten academic notes.
        Leaves original image completely untouched; saves non-destructive processing copy.
        """
        img = cv2.imread(image_path)
        if img is None:
            pil_img = Image.open(image_path).convert("RGB")
            img = np.array(pil_img)[:, :, ::-1]

        # Analyze image quality
        quality = ImagePreprocessor.analyze_image_quality(img)
        h, w = img.shape[:2]

        # 0. Intelligent resolution scaling (avoid over-resizing or pixelating)
        if quality["is_oversized"]:
            max_dim = 2400
            scale = max_dim / float(max(h, w))
            new_w, new_h = int(w * scale), int(h * scale)
            img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
        elif quality["is_small"]:
            scale = 1400.0 / float(max(h, w))
            new_w, new_h = int(w * scale), int(h * scale)
            img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_CUBIC)

        # 1. Grayscale Conversion
        if len(img.shape) == 3 and img.shape[2] == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()

        # 2. Selective Denoising (Bilateral filter preserves edge clarity for faint handwriting)
        if denoise or auto_enhance:
            gray = cv2.bilateralFilter(gray, d=5, sigmaColor=35, sigmaSpace=35)

        # 3. Adaptive Contrast Enhancement (CLAHE)
        if contrast or auto_enhance or quality["is_dark"] or quality["is_low_contrast"]:
            clip_limit = 3.0 if quality["is_dark"] else 2.0
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
            gray = clahe.apply(gray)

        # 4. Selective Sharpening Filter
        if sharpen or (auto_enhance and quality["is_blurry"]):
            kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
            gray = cv2.filter2D(gray, -1, kernel)

        # 5. Deskewing
        if deskew:
            try:
                coords = np.column_stack(np.where(gray < 200))
                if len(coords) > 0:
                    angle = cv2.minAreaRect(coords)[-1]
                    if angle < -45:
                        angle = -(90 + angle)
                    else:
                        angle = -angle
                    if abs(angle) > 0.5 and abs(angle) < 15:
                        (h_g, w_g) = gray.shape[:2]
                        center = (w_g // 2, h_g // 2)
                        M = cv2.getRotationMatrix2D(center, angle, 1.0)
                        gray = cv2.warpAffine(gray, M, (w_g, h_g), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            except Exception:
                pass

        # 6. Adaptive Thresholding (if explicitly requested)
        if threshold:
            gray = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 4
            )

        # Save processed image to output path (non-destructive)
        cv2.imwrite(output_path, gray)
        return output_path

    @staticmethod
    def generate_ocr_variants(image_path: str) -> list:
        """
        Generates OpenCV image variants tailored for multi-pass OCR on handwritten notes.
        Returns a list of (variant_name, image_ndarray) tuples.
        """
        img = cv2.imread(image_path)
        if img is None:
            pil_img = Image.open(image_path).convert("RGB")
            img = np.array(pil_img)[:, :, ::-1]

        h, w = img.shape[:2]
        variants = []

        # Variant 0: Normalized Original Image
        variants.append(("original", img.copy()))

        # Grayscale Base
        if len(img.shape) == 3 and img.shape[2] == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img.copy()

        # Variant 1: 2x Bicubic Upscale + Grayscale (Preserves word spacing and character geometry)
        gray_2x = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
        variants.append(("upscaled_2x", gray_2x))

        # Variant 2: Bilateral Denoising + CLAHE Contrast Enhancement
        denoised = cv2.bilateralFilter(gray_2x, d=7, sigmaColor=50, sigmaSpace=50)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        clahe_enhanced = clahe.apply(denoised)
        variants.append(("bilateral_clahe", clahe_enhanced))

        # Variant 3: Adaptive Gaussian Binarization (Extremely helpful for faint pen ink & numbers)
        adaptive_thresh = cv2.adaptiveThreshold(
            gray_2x, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 10
        )
        variants.append(("adaptive_threshold", adaptive_thresh))

        # Variant 4: Sharpened Contrast Filter
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
        sharpened = cv2.filter2D(gray_2x, -1, kernel)
        variants.append(("sharpened", sharpened))

        return variants

    @staticmethod
    def rotate_image(image_path: str, output_path: str, angle: int) -> str:
        """Rotates image by 90, 180, or 270 degrees."""
        img = cv2.imread(image_path)
        if angle == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif angle == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif angle == 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        cv2.imwrite(output_path, img)
        return output_path
