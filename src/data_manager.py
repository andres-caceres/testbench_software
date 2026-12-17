import collections
import time
from constants import PLOT_WINDOW_SIZE

class DataModel:
    """
    Centralized data store for the Motor Test Rig telemetry.
    Handles the sliding window of data points for real-time plotting.
    """
    def __init__(self):
        # Using deque for efficient sliding window management
        self.data = {
            "control_signal": collections.deque(maxlen=PLOT_WINDOW_SIZE),
            "rpm": collections.deque(maxlen=PLOT_WINDOW_SIZE),
            "thrust_kg": collections.deque(maxlen=PLOT_WINDOW_SIZE),
            "current_a": collections.deque(maxlen=PLOT_WINDOW_SIZE),
            "temp_c": collections.deque(maxlen=PLOT_WINDOW_SIZE),
            "vibration": collections.deque(maxlen=PLOT_WINDOW_SIZE)
        }
        self.current_state = "STATE_BOOT_INIT"
        self.start_time = None
        self.raw_values = {
            "control_signal": 0.0,
            "rpm": 0.0,
            "thrust_kg": 0.0,
            "current_a": 0.0,
            "temp_c": 0.0,
            "vibration": 0.0
        }

    def update_telemetry(self, key, value):
        """
        Updates a specific metric and its corresponding sliding window.
        """
        if key in self.data:
            self.raw_values[key] = float(value)
            elapsed_time = (time.time() - self.start_time) if self.start_time is not None else 0.0
            self.data[key].append((elapsed_time, float(value)))

    def update_state(self, state_name):
        """Updates the current firmware state."""
        self.current_state = state_name
        if state_name == "STATE_RUN_TEST" and self.start_time is None:
            self.start_time = time.time()

    def get_data_for_plot(self, key):
        """Returns the deque of values for a specific plot key."""
        return self.data.get(key, [])

    def get_raw_value(self, key):
        """Returns the latest raw value for a key."""
        return self.raw_values.get(key, 0.0)

    def reset_all_data(self):
        """Clears all historical data points."""
        for key in self.data:
            self.data[key].clear()
