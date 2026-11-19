"""Local, free NSFW check using NudeNet (runs on CPU through onnxruntime, no account or card needed)."""
from .moderation import UnavailableChecker

# Detector classes that make an image unacceptable.
UNSAFE = {
    "FEMALE_GENITALIA_EXPOSED", "MALE_GENITALIA_EXPOSED", "FEMALE_BREAST_EXPOSED",
    "BUTTOCKS_EXPOSED", "ANUS_EXPOSED",
}
THRESHOLD = 0.45


def is_unsafe(detections, threshold=THRESHOLD):
    return any(d["class"] in UNSAFE and d["score"] >= threshold for d in detections)


class NudeNetChecker:
    def __init__(self):
        from nudenet import NudeDetector  # imported lazily: loading the model takes a moment

        self._detector = NudeDetector()

    def is_safe(self, image):
        import numpy as np

        bgr = np.array(image.convert("RGB"))[:, :, ::-1]  # PIL is RGB, the detector expects BGR
        return not is_unsafe(self._detector.detect(bgr))


_checker = None


def get_checker():
    """The NudeNet checker, or a checker that refuses uploads if the model can't be loaded (fail closed)."""
    global _checker
    if _checker is None:
        try:
            _checker = NudeNetChecker()
        except Exception:
            _checker = UnavailableChecker()
    return _checker
