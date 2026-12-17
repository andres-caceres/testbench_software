import sys
import csv
import time
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QPushButton, QComboBox,
                             QTableWidget, QTableWidgetItem, QFrame, QCheckBox,
                             QHeaderView)
from PyQt6.QtCore import Qt, pyqtSignal
from constants import *
from data_manager import DataModel
from serial_worker import SerialWorker, MockSerialWorker
from plot_widgets import RealTimePlotWidget

from main_window_ui import Ui_MainWindow

class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setWindowTitle("ESP32 Motor Test Rig Visualizer")
        self.resize(1000, 850)

        self.data_model = DataModel()
        self.serial_worker = SerialWorker()
        self.connect_worker_signals(self.serial_worker)

        # Setup UI

        # --- Header Section (Connection & Status) ---
        self.status_label.setText(f"State: {self.data_model.current_state}")
        self.status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: blue; padding: 5px;")

        self.port_combo.addItems(["COM0"]) # Placeholder, populated via scan

        self.mock_mode_cb.stateChanged.connect(self.toggle_mock_mode)

        self.connect_btn.clicked.connect(self.toggle_connection)

        # --- Plotting Section ---
        self.plot_container.setFrameStyle(QFrame.Shape.StyledPanel)

        self.plot_widget = RealTimePlotWidget()
        self.plot_layout.addWidget(self.plot_widget)

        # Define telemetry series configuration
        self.telemetry_config = {
            "control_signal": {"label": "Control Signal", "color": "tab:blue"},
            "rpm": {"label": "RPM", "color": "red"},
            "thrust_kg": {"label": "Thrust (kg)", "color": "blue"},
            "current_a": {"label": "Current (A)", "color": "green"},
            "temp_c": {"label": "Temp (C)", "color": "orange"},
            "vibration": {"label": "Vibration", "color": "purple"}
        }
        # Check all the checkboxes by default
        self.control_signal_cb.setChecked(True)
        self.rpm_cb.setChecked(True)
        self.thrust_cb.setChecked(True)
        self.current_cb.setChecked(True)
        self.temp_cb.setChecked(True)
        self.vibration_cb.setChecked(True)
        
        # Initialize lines for all possible series
        for key, config in self.telemetry_config.items():
            if key == "control_signal":
                self.plot_widget.add_series(key, config["label"], config["color"], axis=self.plot_widget.twin_axes)
            else:
                self.plot_widget.add_series(key, config["label"], config["color"])

        # Checkbox logic
        self.rpm_cb.stateChanged.connect(self.update_plot_visibility)
        self.thrust_cb.stateChanged.connect(self.update_plot_visibility)
        self.current_cb.stateChanged.connect(self.update_plot_visibility)
        self.temp_cb.stateChanged.connect(self.update_plot_visibility)
        self.vibration_cb.stateChanged.connect(self.update_plot_visibility)
        self.control_signal_cb.stateChanged.connect(self.update_plot_visibility)

        # --- Data Readout Section ---
        self.readout_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # --- Control Section ---
        self.run_test_btn.setStyleSheet("background-color: orange; font-weight: bold; font-size: 16px;")
        self.run_test_btn.clicked.connect(self.initiate_launch)

        # --- Setup Signals ---
        self.serial_worker.telemetry_received.connect(self.handle_telemetry)
        self.serial_worker.state_changed.connect(self.handle_state_change)
        self.serial_worker.connection_status.connect(self.handle_connection_status)

        # Start the serial thread
        self.serial_worker.start()

        # CSV Logging state
        self.csv_file = None
        self.csv_writer = None

    def connect_worker_signals(self, worker):
        """Connects the signals from the given worker to the UI."""
        worker.telemetry_received.connect(self.handle_telemetry)
        worker.state_changed.connect(self.handle_state_change)
        worker.connection_status.connect(self.handle_connection_status)

    def toggle_mock_mode(self):
        """Switches the serial worker between SerialWorker and MockSerialWorker."""
        self.serial_worker.stop()
        self.serial_worker.wait()

        if self.mock_mode_cb.isChecked():
            self.serial_worker = MockSerialWorker()
            print("Switched to Mock Mode")
        else:
            self.serial_worker = SerialWorker()
            print("Switched to Real Serial Mode")

        self.connect_worker_signals(self.serial_worker)
        self.serial_worker.start()

        # Update UI state
        if not self.mock_mode_cb.isChecked():
            self.connect_btn.setText("Connect")
        else:
            self.connect_btn.setText("Mock Connected")

    def toggle_connection(self):

        port = self.port_combo.currentText()
        if self.serial_worker.serial_conn and self.serial_worker.serial_conn.is_open:
            self.serial_worker.disconnect()
            self.connect_btn.setText("Connect")
        else:
            self.serial_worker.connect_to_port(port)
            self.connect_btn.setText("Disconnect")

    def handle_connection_status(self, connected, message):
        self.connect_btn.setText("Disconnect" if connected else "Connect")
        print(f"Connection Status: {message}")

    def update_plot_visibility(self):
        """Updates the active lines in the plot widget based on checkbox states."""
        for key, config in self.telemetry_config.items():
            checkbox = None
            if key == "rpm": checkbox = self.rpm_cb
            elif key == "thrust_kg": checkbox = self.thrust_cb
            elif key == "current_a": checkbox = self.current_cb
            elif key == "temp_c": checkbox = self.temp_cb
            elif key == "vibration": checkbox = self.vibration_cb
            elif key == "control_signal": checkbox = self.control_signal_cb

            if checkbox:
                line = self.plot_widget.lines.get(key)
                if line is not None:
                    line.set_visible(checkbox.isChecked())
                    
        self.plot_widget.update_legend()
        self.plot_widget.draw()

    def handle_telemetry(self, data):
        # Update data model
        for key, value in data.items():
            key_map = {
                "control_signal": "control_signal",
                "rpm": "rpm",
                "thrust_kg": "thrust_kg",
                "current_a": "current_a",
                "temp_c": "temp_c",
                "vibration": "vibration"
            }
            if key in key_map:
                self.data_model.update_telemetry(key_map[key], value)

                # Update Table
                col = {"control_signal": 0, "rpm": 1, "thrust_kg": 2, "current_a": 3, "temp_c": 4, "vibration": 5}[key_map[key]]
                self.readout_table.setItem(0, col, QTableWidgetItem(str(value)))

        # Update Plot (Overlay)
        # Build a dict of only active series data
        plot_data = {}
        for key in self.plot_widget.lines.keys():
            y_values = self.data_model.get_data_for_plot(key)
            if y_values:
                plot_data[key] = y_values

        if plot_data:
            self.plot_widget.update_plot(plot_data)

        # Log to CSV if in STATE_RUN_TEST
        if self.data_model.current_state == STATE_RUN_TEST:
            if self.csv_writer:
                self.csv_writer.writerow([time.time()] + [self.data_model.raw_values[k] for k in ["control_signal", "rpm", "thrust_kg", "current_a", "temp_c", "vibration"]])

    def handle_state_change(self, state_name):
        self.data_model.update_state(state_name)
        self.status_label.setText(f"State: {state_name}")

        # Enable/Disable simulate button based on state in Mock Mode
        if self.mock_mode_cb.isChecked():
            if state_name == STATE_READY_TO_START:
                self.sim_btn.setEnabled(True)
            elif state_name == STATE_RUN_TEST:
                self.sim_btn.setEnabled(False)
        else:
            self.sim_btn.setEnabled(False)

        if state_name == STATE_RUN_TEST:
            # Start CSV logging
            self.csv_file = "test_log.csv"
            self.csv_file_handle = open(self.csv_file, "a", newline="")
            self.csv_writer = csv.writer(self.csv_file_handle)
            self.csv_writer.writerow(["timestamp", "control_signal", "rpm", "thrust_kg", "current_a", "temp_c", "vibration"])
            print(f"Started logging to {self.csv_file}")
        elif state_name == STATE_TEST_COMPLETE:
            if self.csv_file_handle:
                self.csv_file_handle.close()
                self.csv_file_handle = None
                self.csv_writer = None
            print("Logging finished.")


    def initiate_launch(self):
        """Prepares the rig for the start button press."""
        if self.data_model.current_state == STATE_IDLE_MENU:
            self.data_model.update_state(STATE_READY_TO_START)
            if self.mock_mode_cb.isChecked():
                self.sim_btn.setEnabled(True)
        else:
            print(f"Launch failed: current state is {self.data_model.current_state}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
