import sys
import csv
import time
from PyQt6.QtWidgets import (QApplication, QDialog, QMainWindow, QMessageBox, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QPushButton, QComboBox,
                             QTableWidget, QTableWidgetItem, QFrame, QCheckBox,
                             QHeaderView)
from PyQt6.QtCore import Qt, pyqtSignal
from constants import *
from data_manager import DataModel
from serial_worker import SerialWorker, MockSerialWorker
from plot_widgets import RealTimePlotWidget

from main_window_ui import Ui_MainWindow
from new_test_dialog_ui import Ui_NewTestDialog
from bench_test import BenchTest, TestMetadata, ManualParameters, AutomaticParameters, TelemetryData, TestType

class NewTestDialog(QDialog, Ui_NewTestDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.setWindowTitle("Create New Test")
        self.setModal(True)
        self.default_test_name = "Test_01"
        self.name_manually_edited = False  # Track user edits explicitly
        self.name_le.setText(self.default_test_name)

        self.new_test = None  # Will hold the BenchTest instance after acceptance

        # Connect signals
        self.auto_rb.toggled.connect(self.changeTestType)
        self.manual_rb.toggled.connect(self.changeTestType)
        self.motor_le.textChanged.connect(self.updateTestName)
        self.esc_le.textChanged.connect(self.updateTestName)
        self.name_le.textEdited.connect(self.onNameEdited)

        # For the automatic case where total duration is calculated from interval time and number of intervals
        self.increment_interval_spinBox.valueChanged.connect(self.updateTotalDuration)
        self.total_steps_spinBox.valueChanged.connect(self.updateTotalDuration)

        self.updateTestName()  # Initialize the test name
        self.changeTestType()  # Initialize the dialog based on the default selection

    def onNameEdited(self, text):
        """Fires only when the user physically types in the name field."""
        self.name_manually_edited = True

    def updateTestName(self):
        """Updates the test name based on motor and ESC inputs."""
        if self.name_manually_edited:
            return

        motor = self.motor_le.text().strip()
        esc = self.esc_le.text().strip()

        parts = [self.default_test_name]
        if motor:
            parts.append(motor)
        if esc:
            parts.append(esc)
        text = "_".join(parts)
        if len(text) > self.name_le.maxLength():
            text = text[:self.name_le.maxLength()]
        self.name_le.setText(text)

    def changeTestType(self):
        """Adjusts the dialog fields based on the selected test type."""

        self.test_duration_spinBox.setValue(self.test_duration_spinBox.minimum())

        if self.auto_rb.isChecked():
            self.test_duration_spinBox.setEnabled(False)

            # Show automatic test parameters
            self.start_setpoint_spinBox.setValue(self.start_setpoint_spinBox.minimum())
            self.start_setpoint_spinBox.show()
            self.start_setpoint_lb.show()
            self.end_setpoint_spinBox.setValue(self.end_setpoint_spinBox.maximum())
            self.end_setpoint_spinBox.show()
            self.end_setpoint_lb.show()
            self.setpoint_increment_spinBox.setValue(self.setpoint_increment_spinBox.minimum())
            self.setpoint_increment_lb.show()
            self.setpoint_increment_spinBox.show()
            self.setpoint_increment_spinBox.setValue(self.setpoint_increment_spinBox.minimum())
            self.increment_interval_lb.show()
            self.increment_interval_spinBox.show()
            self.total_steps_spinBox.setValue(self.total_steps_spinBox.minimum())
            self.total_steps_lb.show()
            self.total_steps_spinBox.show()

            # Hide manual test parameters
            self.setpoint_lb.hide()
            self.setpoint_spinBox.hide()

        else:
            self.test_duration_spinBox.setEnabled(True)

            # Hide automatic test parameters
            self.test_duration_spinBox.setEnabled(True)
            self.start_setpoint_spinBox.hide()
            self.start_setpoint_lb.hide()
            self.end_setpoint_spinBox.hide()
            self.end_setpoint_lb.hide()
            self.setpoint_increment_lb.hide()
            self.setpoint_increment_spinBox.hide()
            self.increment_interval_lb.hide()
            self.increment_interval_spinBox.hide()
            self.total_steps_lb.hide()
            self.total_steps_spinBox.hide()

            # Show manual test parameters
            self.setpoint_spinBox.setValue(self.setpoint_spinBox.minimum())
            self.setpoint_lb.show()
            self.setpoint_spinBox.show()

    def updateTotalDuration(self):
        """Calculates total test duration for automatic tests and updates the total time spinbox."""
        if not self.auto_rb.isChecked():
            return

        interval_time = self.increment_interval_spinBox.value()
        num_intervals = self.total_steps_spinBox.value()
        total_duration = interval_time * num_intervals
        if total_duration > self.test_duration_spinBox.maximum():
            total_duration = self.test_duration_spinBox.maximum()

        self.test_duration_spinBox.setValue(total_duration)

    def accept(self):
        """Overrides QDialog.accept() to validate fields before closing."""
        errors = []

        test_name = self.name_le.text().strip()
        if not test_name:
            errors.append("Test name cannot be empty.")

        if self.auto_rb.isChecked():
            if self.interval_time_sb.value() <= 0:
                errors.append("Interval Time must be greater than 0.")
            if self.num_intervals_sb.value() <= 0:
                errors.append("Number of Intervals must be greater than 0.")
            if self.setpoint_increment_sb.value() == 0:
                errors.append("Setpoint Increment cannot be 0.")
            if self.start_setpoint_sb.value() == self.end_setpoint_sb.value():
                errors.append("Start Setpoint and End Setpoint cannot be equal.")

        if errors:
            QMessageBox.warning(self, "Invalid Test Configuration", "\n".join(errors))
            return  # Stay open without calling super().accept()
        
        # Validation passed — create object and close dialog
        test_metadata =TestMetadata(
                    name=self.name_le.text().strip(),
                    motor=self.motor_le.text().strip() if self.motor_le.text() else None,
                    esc=self.esc_le.text().strip() if self.esc_le.text() else None,
                    battery=self.battery_le.text().strip() if self.battery_le.text() else None,
                    description=self.description_plainTextEdit.toPlainText().strip() if self.description_plainTextEdit.toPlainText() else None
                )
        
        if self.auto_rb.isChecked():
            self.new_test = BenchTest(
                test_type=TestType.AUTOMATIC,
                metadata=test_metadata,
                parameters=AutomaticParameters(
                    start_setpoint=self.start_setpoint_spinBox.value(),
                    end_setpoint=self.end_setpoint_spinBox.value(),
                    setpoint_increment=self.setpoint_increment_spinBox.value(),
                    increment_interval=self.increment_interval_spinBox.value(),
                    total_steps=self.total_steps_spinBox.value()
                )
            )
        else:
            self.new_test = BenchTest(
                test_type=TestType.MANUAL,
                metadata=test_metadata,
                parameters=ManualParameters(
                    setpoint=self.setpoint_spinBox.value(),
                    test_duration=self.test_duration_spinBox.value()
                )
            )
        
        super().accept()


class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.setWindowTitle("ESP32 Motor Test Rig Visualizer")
        self.resize(1000, 850)

        self.data_model = DataModel()
        self.serial_worker = SerialWorker()
        self.connect_worker_signals(self.serial_worker)

        self.current_test = None  # Will hold the current BenchTest instance

        # Setup UI

        # --- Header Section (Connection & Status) ---
        self.status_label.setText(f"State: {self.data_model.current_state}")
        self.status_label.setStyleSheet("font-weight: bold; font-size: 14px; color: blue; padding: 5px;")

        self.port_combo.addItems(["COM0"]) # Placeholder, populated via scan

        self.mock_mode_cb.stateChanged.connect(self.toggle_mock_mode)

        self.connect_btn.clicked.connect(self.toggle_connection)

        self.actionNew_Test.triggered.connect(self.open_new_test_dialog) 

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

    def open_new_test_dialog(self):
        dialog = NewTestDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.current_test = dialog.new_test
            self.current_test_le.setText(self.current_test.metadata.name)
            print("New Test Configuration Accepted:")
        else:
            print("New Test Configuration Cancelled.")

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
