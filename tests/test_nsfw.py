import io

from PIL import Image

from spectrum import nsfw
from spectrum.moderation import UnavailableChecker


def test_unsafe_classification_uses_class_and_threshold():
    assert nsfw.is_unsafe([{"class": "BUTTOCKS_EXPOSED", "score": 0.9}])
    assert not nsfw.is_unsafe([{"class": "BUTTOCKS_EXPOSED", "score": 0.2}])
    assert not nsfw.is_unsafe([{"class": "FACE_FEMALE", "score": 0.99}, {"class": "FEET_COVERED", "score": 0.9}])
    assert not nsfw.is_unsafe([])


def test_real_model_loads_and_accepts_a_plain_image():
    checker = nsfw.get_checker()
    assert not isinstance(checker, UnavailableChecker), "NudeNet model failed to load"
    img = Image.new("RGB", (320, 320), "white")
    assert checker.is_safe(img) is True
