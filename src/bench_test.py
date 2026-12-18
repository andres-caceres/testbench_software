from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional


class TestType(str, Enum):
    MANUAL = "manual"
    AUTOMATIC = "automatic"


@dataclass
class TestMetadata:
    name: str = "New Test"
    motor: Optional[str] = None
    esc: Optional[str] = None
    battery: Optional[str] = None
    description: Optional[str] = None


@dataclass
class ManualParameters:
    setpoint: int = 1
    test_duration: int = 1


@dataclass
class AutomaticParameters:
    start_setpoint: int = 1
    end_setpoint: int = 1023
    setpoint_increment: int = 1
    increment_interval: int = 1
    total_steps: int = 1


@dataclass
class TelemetryData:
    control_signal: list = field(default_factory=list)
    rpm: list = field(default_factory=list)
    thrust_kg: list = field(default_factory=list)
    current_a: list = field(default_factory=list)
    temp_c: list = field(default_factory=list)
    vibration: list = field(default_factory=list)

    def to_dict(self) -> dict:
        """Matches the dict format expected by your RealTimePlotWidget.update_plot()."""
        return asdict(self)


@dataclass
class BenchTest:
    test_type: TestType
    metadata: TestMetadata = field(default_factory=TestMetadata)
    parameters: ManualParameters | AutomaticParameters = field(default_factory=ManualParameters)
    raw_data: TelemetryData = field(default_factory=TelemetryData)

    def to_dict(self) -> dict:
        return {
            "test_type": self.test_type.value,
            "metadata": asdict(self.metadata),
            "parameters": asdict(self.parameters),
            "raw_data": self.raw_data.to_dict(),
        }