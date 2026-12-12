"""Declarative profile contract; no executable presentation or external URLs."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class StrictProfileModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

class Presentation(StrictProfileModel):
    template: Literal["classic", "modern"] = "classic"
    layout: Literal["columns", "stacked"] = "columns"
    density: Literal["comfortable", "compact"] = "comfortable"
    palette: Literal["neutral", "blue", "high_contrast"] = "neutral"
    show_progress: bool = True
    show_timer: bool = True

class Structure(StrictProfileModel):
    modes: list[Literal["faithful", "training"]] = Field(min_length=1, max_length=2)
    durations: list[int] = Field(min_length=1, max_length=48)
    default_duration: int = Field(ge=5, le=240)
    listening_modes: list[Literal["collective", "individual"]] = Field(min_length=1, max_length=2)
    warning_minutes: list[int] = Field(default_factory=lambda: [10, 5, 1], max_length=10)

    @model_validator(mode="after")
    def check_structure(self):
        for values in (self.modes, self.durations, self.listening_modes, self.warning_minutes):
            if len(values) != len(set(values)):
                raise ValueError("No se permiten valores duplicados")
        if any(not 5 <= d <= 240 for d in self.durations) or self.default_duration not in self.durations:
            raise ValueError("Duraciones incompatibles")
        if any(not 0 < w < min(self.durations) for w in self.warning_minutes):
            raise ValueError("Avisos incompatibles con la duración mínima")
        if "faithful" in self.modes and (not set(self.durations) <= {30, 60} or self.listening_modes != ["collective"]):
            raise ValueError("El motor actual solo admite 30/60 minutos y escucha colectiva en modalidad fiel")
        return self

class EvaluationProfile(StrictProfileModel):
    schema_version: Literal[1] = 1
    key: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,63}$")
    title: str = Field(min_length=1, max_length=160)
    reference_kind: Literal["historical_reference", "synthetic_training"]
    academic_year: str | None = Field(default=None, pattern=r"^20[0-9]{2}/20[0-9]{2}$")
    references: list[str] = Field(default_factory=list, max_length=20)
    presentation: Presentation = Field(default_factory=Presentation)
    structure: Structure

    @model_validator(mode="after")
    def check_reference(self):
        if any(not r.strip() or len(r) > 500 for r in self.references):
            raise ValueError("Referencias textuales no válidas")
        if self.reference_kind == "historical_reference" and (not self.academic_year or not self.references):
            raise ValueError("La referencia histórica requiere curso y fuentes")
        if self.reference_kind == "synthetic_training" and self.structure.modes != ["training"]:
            raise ValueError("Un perfil sintético solo admite entrenamiento")
        if self.academic_year:
            a, b = map(int, self.academic_year.split("/"))
            if b != a + 1:
                raise ValueError("Curso académico no válido")
        return self
