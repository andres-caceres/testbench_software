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
    def __init__(self, parent=None):
        self.fig = Figure(figsize=(5, 4), dpi=80, facecolor='white')
        self.axes = self.fig.add_subplot(111)
        self.twin_axes = self.axes.twinx()

        # Lock the right-side axis to 0-100
        self.twin_axes.set_ylim(0, 100)
        self.twin_axes.set_autoscaley_on(False)
        self.twin_axes.set_ylabel("Control Signal (0-100)", color="tab:blue")
        self.twin_axes.tick_params(axis='y', colors="tab:blue")

        # Grid lines: keep X/Y grid on primary axis, add styled Y grid for the right axis
        self.axes.grid(True)
        self.twin_axes.grid(True, axis='y', linestyle='--', alpha=0.5, color='tab:blue')

        super().__init__(self.fig)

        # Dictionary to store line objects: {key: line_object}
        self.lines = {}
        self.x_data_len = 0
        self.fig.subplots_adjust(left=0.02, right=0.98, top=0.97, bottom=0.04)

    def add_series(self, key, label, color=None, axis=None):
        """Adds a new series to the plot."""
        if axis is not None:
            target_axis = axis
        else:
            target_axis = self.axes

        line, = target_axis.plot([], [], label=label, color=color)
        self.lines[key] = line

        # Combine handles and labels from both axes into a single legend
        handles1, labels1 = self.axes.get_legend_handles_labels()
        handles2, labels2 = self.twin_axes.get_legend_handles_labels()
        self.axes.legend(handles1 + handles2, labels1 + labels2, loc='upper right')

        self.draw()

    def update_plot(self, data_dict):
        """
        Updates the plot with a dictionary of data pairs.
        data_dict: {key: list_of_tuples_of_timestamp_and_value}
        """
        all_y_values = []
        max_timestamp = 0.0

        for key, data_pairs in data_dict.items():
            if key in self.lines:
                line = self.lines[key]
                if not line.get_visible():
                    continue
                x_coords = [pair[0] for pair in data_pairs]
                y_coords = [pair[1] for pair in data_pairs]

                line.set_data(x_coords, y_coords)

                # Only auto-scale self.axes using series that belong to it
                if line.axes is self.axes:
                    all_y_values.extend(y_coords)

                if x_coords:
                    max_timestamp = max(max_timestamp, max(x_coords))

        # Adjust y-limits for primary axis
        if all_y_values:
            ymin, ymax = min(all_y_values), max(all_y_values)
            margin = (ymax - ymin) * 0.1 if ymax != ymin else 1.0
            self.axes.set_ylim(ymin - margin, ymax + margin)

        # Ensure the right-side axis stays fixed at 0 to 100
        self.twin_axes.set_ylim(0, 100)

        # Adjust x-limits for sliding window
        if max_timestamp > 0:
            xmin = max(0.0, max_timestamp - PLOT_WINDOW_SECONDS)
            self.axes.set_xlim(xmin, max_timestamp)

        self.draw()

    def update_legend(self):
        """Rebuilds a single unified legend containing only visible series from both axes."""
        # Remove any existing legends from both axes first
        for ax in (self.axes, self.twin_axes):
            legend = ax.get_legend()
            if legend is not None:
                legend.remove()

        # Collect visible lines from both axes into one list
        visible_lines = [
            line for ax in (self.axes, self.twin_axes)
            for line in ax.get_lines()
            if line.get_visible()
        ]

        if visible_lines:
            labels = [line.get_label() for line in visible_lines]
            # Attach to twin_axes so the legend always draws on top of both axes' lines/grids
            self.twin_axes.legend(
                visible_lines,
                labels,
                loc='upper right',
            )

    def clear_plot(self):
        for line in self.lines.values():
            line.set_data([], [])
        self.axes.relim()
        self.axes.set_xlim(0, 100)
        self.twin_axes.set_ylim(0, 100)
        self.draw()