import time
import threading
import serial
import serial.tools.list_ports
import random
from PyQt6.QtCore import QThread, pyqtSignal
from constants import DEFAULT_BAUD_RATE

class SerialWorker(QThread):
    """
    Worker thread for handling non-blocking serial communication.
    Emits signals for new telemetry data, state changes, and connection status.
    """
    telemetry_received = pyqtSignal(dict)
    state_changed = pyqtSignal(str)
    connection_status = pyqtSignal(bool, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, port=None, baudrate=DEFAULT_BAUD_RATE):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.serial_conn = None
        self.running = True

    def run(self):
        """Main loop for serial communication."""
        try:
            while self.running:
                if self.serial_conn is None and self.port:
                    try:
                        self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
                        self.connection_status.emit(True, f"Connected to {self.port}")
                    except Exception as e:
                        self.error_occurred.emit(str(e))
                        self.connection_status.emit(False, f"Failed to connect to {self.port}")
                        time.sleep(1)
                        continue
                elif self.serial_conn is None and not self.port:
                    self.connection_status.emit(False, "No port specified")
                    time.sleep(1)
                    continue

                if self.serial_conn and self.serial_conn.is_open:
                    line = self.serial_conn.readline().decode('utf-8').strip()
                    if line:
                        self._parse_line(line)
                else:
                    self.connection_status.emit(False, "Disconnected")
                    time.sleep(1)
        except Exception as e:
            self.error_occurred.emit(str(e))
            self.connection_status.emit(False, "Error")

    def _parse_line(self, line):
        """
        Parses Arduino Serial Plotter format: key:value,key:value...
        Example: sc:250,rpm:4820,thrust_kg:1.42,current_a:8.35,temp_c:34
        """
        try:
            parts = line.split(',')
            data = {}
            for part in parts:
                if ':' in part:
                    k, v = part.split(':', 1)
                    data[k.strip()] = v.strip()

            # Separate state vs telemetry
            # If the line contains a state change or just telemetry
            if "sc" in data: # 'sc' usually indicates a state/status code in our spec
                self.state_changed.emit(data.get("sc", "UNKNOWN"))

            # Convert values to floats where possible and emit
            telemetry = {}
            # Ensure control_signal is first if it exists
            if "control_signal" in data:
                telemetry["control_signal"] = float(data["control_signal"]) if isinstance(data["control_signal"], str) and data["control_signal"].replace('.', '', 1).isdigit() else data["control_signal"]

            for k, v in data.items():
                if k == "control_signal":
                    continue
                try:
                    telemetry[k] = float(v)
                except ValueError:
                    telemetry[k] = v

            self.telemetry_received.emit(telemetry)
        except Exception as e:
            print(f"Parsing error: {e}")

    def connect_to_port(self, port, baudrate=None):
        """Connects to the specified serial port."""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.port = port
        if baudrate:
            self.baudrate = baudrate
        self.serial_conn = None  # Force re-initialization in run() loop
        print(f"Attempting to connect to {port} at {self.baudrate}")

    def stop(self):
        """Stops the worker thread."""
        self.running = False
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()

    def disconnect(self):
        """Disconnects the serial connection."""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.serial_conn = None
        print("Disconnected from serial port.")


class MockSerialWorker(QThread):
    """
    Worker thread for simulating serial communication for testing purposes.
    Emits fake telemetry data and state changes.
    """
    telemetry_received = pyqtSignal(dict)
    state_changed = pyqtSignal(str)
    connection_status = pyqtSignal(bool, str)
    error_occurred = pyqtSignal(str)

    def __init__(self, baudrate=DEFAULT_BAUD_RATE):
        super().__init__()
        self.running = True
        self.current_state = "STATE_IDLE_MENU"
        self.serial_conn = None
        self.baudrate = baudrate
        self.manual_state_override = False

    def run(self):
        print("Starting Mock Serial Worker...")
        self.connection_status.emit(True, "Connected to MOCK_PORT")

        # Initial state
        self.state_changed.emit(self.current_state)

        step = 0
        while self.running:
            step += 1

            # Handle state transitions
            if not self.manual_state_override:
                # Auto-cycle through states for testing purposes,
                # but it will stay in READY_TO_START until manually overridden
                # or it will cycle normally if we want to test full flow.
                # For Mock Mode, let's make it cycle normally but quickly for testing.
                if step % 50 == 0:
                    states = ["STATE_IDLE_MENU", "STATE_READY_TO_START", "STATE_RUN_TEST", "STATE_TEST_COMPLETE", "STATE_FAULT_STOP"]
                    self.current_state = states[(step // 50) % len(states)]
                    self.state_changed.emit(self.current_state)

            # Generate fake telemetry
            telemetry = {
                "control_signal": random.uniform(0, 100),
                "rpm": random.uniform(1000, 5000),
                "thrust_kg": random.uniform(0, 10),
                "current_a": random.uniform(0, 20),
                "temp_c": random.uniform(30, 90),
                "vibration": random.uniform(0, 5)
            }

            if self.current_state == "STATE_FAULT_STOP":
                telemetry["rpm"] = 0
                telemetry["temp_c"] = 100.0
                telemetry["current_a"] = 25.0

            self.telemetry_received.emit(telemetry)
            time.sleep(0.05) # 50ms interval

    def set_state(self, state_name):
        """Sets the internal state and emits it. Overrides auto-cycling."""
        print(f"MockWorker: Setting state to {state_name}")
        self.current_state = state_name
        self.manual_state_override = True
        self.state_changed.emit(self.current_state)

    def stop(self):
        """Stops the worker thread."""
        self.running = False

    def disconnect(self):
        """Disconnects the mock serial connection."""
        print("Disconnected from MOCK_PORT")
