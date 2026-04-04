import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import cv2
import numpy as np
from utils import calculate_angle
import urllib.request
import os

MODEL_PATH = "pose_landmarker_full.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"

# Landmark indices (same as old PoseLandmark enum)
LEFT_HIP, LEFT_KNEE, LEFT_ANKLE = 23, 25, 27
RIGHT_HIP, RIGHT_KNEE, RIGHT_ANKLE = 24, 26, 28

class WarriorAnalyzer:
    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            print("Downloading pose model...")
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
            print("Download complete.")

        base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.PoseLandmarkerOptions(
            base_options=base_options,
            output_segmentation_masks=False
        )
        self.detector = vision.PoseLandmarker.create_from_options(options)
        self.reset_counters()

    def reset_counters(self):
        self.rep_count = 0
        self.hold_frames = 0

    def process_video(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = self.detector.detect(mp_image)

        error_text = ""
        angle = 0
        image = frame.copy()

        try:
            lm = results.pose_landmarks[0]  # first person

            def pt(idx):
                return [lm[idx].x, lm[idx].y]

            front_knee_angle = calculate_angle(pt(LEFT_HIP), pt(LEFT_KNEE), pt(LEFT_ANKLE))
            back_leg_angle   = calculate_angle(pt(RIGHT_HIP), pt(RIGHT_KNEE), pt(RIGHT_ANKLE))
            angle = front_knee_angle

            if back_leg_angle < 150:
                error_text = "Keep your back leg straight"
            elif front_knee_angle > 120 or front_knee_angle < 70:
                error_text = "Bend front knee to 90 degrees"
            else:
                self.hold_frames += 1

            if self.hold_frames > 0 and self.hold_frames % 30 == 0:
                self.rep_count += 1

            # Draw landmarks manually
            h, w = image.shape[:2]
            for landmark in lm:
                cx, cy = int(landmark.x * w), int(landmark.y * h)
                cv2.circle(image, (cx, cy), 4, (0, 255, 0), -1)

        except (IndexError, Exception):
            pass

        return {
            "frame": image,
            "rep_count": self.rep_count,
            "error_text": error_text,
            "angle": int(angle)
        }

    def generate_report(self):
        return f"Warrior Pose Session Ended. Total Hold Time: {self.rep_count} seconds."
