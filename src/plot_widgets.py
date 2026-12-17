import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt
from constants import PLOT_WINDOW_SECONDS

class RealTimePlotWidget(FigureCanvasQTAgg):
    """
    A custom Matplotlib widget for PyQt6 that handles real-time telemetry plotting.
    Supports an overlay of multiple series.
    """
    def __init__(self, parent=None, title="Telemetry"):
        self.fig = Figure(figsize=(5, 4), dpi=100, facecolor='white')
        self.axes = self.fig.add_subplot(111)
        self.axes.set_title(title)
        self.axes.grid(True)
        super().__init__(self.fig)

        # Dictionary to store line objects: {key: line_object}
        self.lines = {}
        self.x_data_len = 0
        self.fig.tight_layout()

    def add_series(self, key, label, color=None):
        """Adds a new series to the plot."""
        line, = self.axes.plot([], [], label=label, color=color)
        self.lines[key] = line
        self.axes.legend(loc='upper right')
        self.draw()

    def update_plot(self, data_dict, title="Telemetry"):
        """
        Updates the plot with a dictionary of data pairs.
        data_dict: {key: list_of_tuples_of_timestamp_and_value}
        """
        self.axes.set_title(title)

        all_y_values = []
        max_timestamp = 0.0

        for key, data_pairs in data_dict.items():
            if key in self.lines:
                line = self.lines[key]
                # data_pairs is [(t1, v1), (t2, v2), ...]
                x_coords = [pair[0] for pair in data_pairs]
                y_coords = [pair[1] for pair in data_pairs]

                line.set_data(x_coords, y_coords)
                all_y_values.extend(y_coords)

                if x_coords:
                    max_timestamp = max(max_timestamp, max(x_coords))

        # Adjust y-limits
        if all_y_values:
            ymin, ymax = min(all_y_values), max(all_y_values)
            margin = (ymax - ymin) * 0.1 if ymax != ymin else 1.0
            self.axes.set_ylim(ymin - margin, ymax + margin)

        # Adjust x-limits for sliding window
        if max_timestamp > 0:
            xmin = max(0.0, max_timestamp - PLOT_WINDOW_SECONDS)
            self.axes.set_xlim(xmin, max_timestamp)

        self.draw()

    def clear_plot(self):
        for line in self.lines.values():
            line.set_data([], [])
        self.axes.relim(xmin=0, xmax=100)
        self.draw()
