import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import cv2
import os
import urllib.request
from utils import calculate_angle

MODEL_PATH = "pose_landmarker_full.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"

LEFT_HIP, LEFT_KNEE, LEFT_ANKLE = 23, 25, 27

class SquatAnalyzer:
    def __init__(self):
        if not os.path.exists(MODEL_PATH):
            print("Downloading pose model...")
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

        options = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
            output_segmentation_masks=False
        )
        self.detector = vision.PoseLandmarker.create_from_options(options)
        self.reset_counters()

    def reset_counters(self):
        self.rep_count = 0
        self.stage = None

    def process_video(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        results = self.detector.detect(mp_image)

        error_text = ""
        angle = 0
        image = frame.copy()

        try:
            lm = results.pose_landmarks[0]

            def pt(idx):
                return [lm[idx].x, lm[idx].y]

            angle = calculate_angle(pt(LEFT_HIP), pt(LEFT_KNEE), pt(LEFT_ANKLE))

            if angle > 160:
                if self.stage == 'down':
                    self.rep_count += 1
                self.stage = 'up'
            elif angle < 100:
                self.stage = 'down'

            if 100 < angle < 140 and self.stage == 'down':
                error_text = "Bend your knees more"

            h, w = image.shape[:2]
            for landmark in lm:
                cv2.circle(image, (int(landmark.x * w), int(landmark.y * h)), 4, (0, 255, 0), -1)

        except Exception:
            pass

        return {
            "frame": image,
            "rep_count": self.rep_count,
            "error_text": error_text,
            "angle": int(angle)
        }

    def generate_report(self):
        return f"Squat Session Ended. Total Reps: {self.rep_count}."
