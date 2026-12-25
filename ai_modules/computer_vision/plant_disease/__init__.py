"""Dedicated plant leaf validation, PlantVillage disease classification, and agricultural recommendations."""

from ai_modules.computer_vision.plant_disease.disease_classifier import (
    SUPPORTED_PLANT_DISEASE_CLASSES,
    classify_plant_disease,
    get_supported_plant_classes,
)
from ai_modules.computer_vision.plant_disease.leaf_validator import validate_plant_leaf
from ai_modules.computer_vision.plant_disease.recommendations import get_disease_recommendations

__all__ = [
    "SUPPORTED_PLANT_DISEASE_CLASSES",
    "classify_plant_disease",
    "get_supported_plant_classes",
    "get_disease_recommendations",
    "validate_plant_leaf",
]
