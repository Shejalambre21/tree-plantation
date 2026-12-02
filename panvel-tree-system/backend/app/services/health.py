"""Swappable disease-detection layer. Every third-party call goes through DiseaseDetectionService."""
import mimetypes, os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import requests
from ..config import settings
from .. import constants as C


class DetectionError(Exception):
    pass


@dataclass
class Detection:
    name: str | None
    score: float
    provider: str
    raw: dict = field(default_factory=dict)


class DiseaseDetectionService(ABC):
    @abstractmethod
    def detect(self, image_path: str) -> Detection: ...


class PlantNetDiseaseService(DiseaseDetectionService):
    """Pl@ntNet POST /v2/diseases/identify. One request = one plant, 1 credit (shares the
    500/day free quota). It is trained on CLOSE-UP leaf/plant photos, not canopy-from-altitude."""
    FIELD = "images"   # confirm against https://my.plantnet.org/doc/api/diseases (docs example shows 'image')

    def __init__(self, api_key, url, timeout=40):
        self.api_key, self.url, self.timeout = api_key, url, timeout

    def detect(self, image_path):
        if not self.api_key:
            raise DetectionError("Pl@ntNet API key is not configured")
        mime = mimetypes.guess_type(image_path)[0] or "image/jpeg"
        try:
            with open(image_path, "rb") as f:
                r = requests.post(self.url, params={"api-key": self.api_key, "lang": "en"},
                                  files=[(self.FIELD, (os.path.basename(image_path), f, mime))],
                                  timeout=self.timeout)
            if r.status_code == 404:                      # nothing recognised
                return Detection(None, 0.0, "plantnet", {"status": 404})
            r.raise_for_status()
            data = r.json()
        except (requests.RequestException, ValueError) as e:
            raise DetectionError(str(e)) from e
        results = data.get("results") or []
        if not results:
            return Detection(None, 0.0, "plantnet", data)
        top = results[0]
        # response shape differs by version -> read defensively
        name = top.get("name") or top.get("label") or (top.get("disease") or {}).get("name")
        return Detection(name, float(top.get("score", 0) or 0), "plantnet", data)


class MockDiseaseService(DiseaseDetectionService):
    """For local development without an API key (DISEASE_PROVIDER=mock)."""
    def detect(self, image_path):
        return Detection("Leaf spot", 0.62, "mock")


def get_disease_service() -> DiseaseDetectionService:
    if settings.disease_provider == "mock":
        return MockDiseaseService()
    return PlantNetDiseaseService(settings.plantnet_api_key, settings.plantnet_url)


def classify(canopy, detection) -> str:
    """Transparent rules (thresholds in config.py):
    1. green fraction below dead_green_fraction            -> DEAD
    2. disease API top score >= disease_min_score          -> DISEASED
    3. yellow/brown fraction >= yellow_brown_fraction      -> DISEASED
    4. otherwise                                           -> ALIVE_HEALTHY
    """
    if canopy.green_fraction < settings.dead_green_fraction:
        return C.DEAD
    if detection and detection.name and detection.score >= settings.disease_min_score:
        return C.DISEASED
    if canopy.yellow_brown_fraction >= settings.yellow_brown_fraction:
        return C.DISEASED
    return C.ALIVE_HEALTHY
