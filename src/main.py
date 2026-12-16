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

        self.port_combo.addItems(["COM1", "COM2", "COM3", "COM4", "COM5"]) # Placeholder, populated via scan

        self.mock_mode_cb.stateChanged.connect(self.toggle_mock_mode)

        self.connect_btn.clicked.connect(self.toggle_connection)

        # --- Plotting Section ---
        self.plot_container.setFrameStyle(QFrame.Shape.StyledPanel)

        self.plot_selector_cb.addItems(["RPM", "Thrust (kg)", "Current (A)", "Temp (C)"])
        self.plot_selector_cb.currentIndexChanged.connect(self.change_plot)

        self.plot_widget = RealTimePlotWidget(title="RPM")
        self.plot_layout.addWidget(self.plot_widget)

        # --- Data Readout Section ---
        self.readout_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # --- Control Section ---
        self.launch_btn.setStyleSheet("background-color: orange; font-weight: bold; font-size: 16px;")
        self.launch_btn.clicked.connect(self.initiate_launch)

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

    def handle_telemetry(self, data):
        # Update data model
        for key, value in data.items():
            key_map = {
                "rpm": "rpm",
                "thrust_kg": "thrust_kg",
                "current_a": "current_a",
                "temp_c": "temp_c",
                "vibration": "vibration"
            }
            if key in key_map:
                self.data_model.update_telemetry(key_map[key], value)

                # Update Table
                col = {"rpm": 0, "thrust_kg": 1, "current_a": 2, "temp_c": 3, "vibration": 4}[key_map[key]]
                self.readout_table.setItem(0, col, QTableWidgetItem(str(value)))

        # Update Plot
        if "RPM" in self.plot_selector_cb.currentText(): matched_key = "rpm"
        elif "Thrust" in self.plot_selector_cb.currentText(): matched_key = "thrust_kg"
        elif "Current" in self.plot_selector_cb.currentText(): matched_key = "current_a"
        elif "Temp" in self.plot_selector_cb.currentText(): matched_key = "temp_c"
        else: matched_key = None

        if matched_key:
            y_values = self.data_model.get_data_for_plot(matched_key)
            self.plot_widget.update_plot(y_values, title=self.plot_selector_cb.currentText())

        # Log to CSV if in STATE_RUN_TEST
        if self.data_model.current_state == STATE_RUN_TEST:
            if self.csv_writer:
                self.csv_writer.writerow([time.time()] + [self.data_model.raw_values[k] for k in ["rpm", "thrust_kg", "current_a", "temp_c"]])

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
            self.csv_writer = csv.writer(open(self.csv_file, "a", newline=""))
            self.csv_writer.writerow(["timestamp", "rpm", "thrust_kg", "current_a", "temp_c"])
            print(f"Started logging to {self.csv_file}")
        elif state_name == STATE_TEST_COMPLETE:
            if self.csv_writer:
                self.csv_writer.close()
                self.csv_writer = None
            print("Logging finished.")

    def change_plot(self):
        self.plot_widget.axes.set_title(self.plot_selector_cb.currentText())
        self.plot_widget.draw()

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
