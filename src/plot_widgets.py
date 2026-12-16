import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt

class RealTimePlotWidget(FigureCanvasQTAgg):
    """
    A custom Matplotlib widget for PyQt6 that handles real-time telemetry plotting.
    """
    def __init__(self, parent=None, title="Telemetry"):
        self.fig = Figure(figsize=(5, 4), dpi=100, facecolor='white')
        self.axes = self.fig.add_subplot(111)
        self.axes.set_title(title)
        self.axes.grid(True)
        super().__init__(self.fig)

        self.x_data = []
        self.y_data = []
        self.line, = self.axes.plot([], [], label=title)
        self.axes.legend()
        self.fig.tight_layout()

    def update_plot(self, y_values, title="Telemetry"):
        """
        Updates the plot with a new set of y-values.
        Assumes x-values are sequential indices.
        """
        self.axes.set_title(title)
        self.line.set_data(range(len(y_values)), y_values)

        # Adjust limits dynamically
        if y_values:
            ymin, ymax = min(y_values), max(y_values)
            margin = (ymax - ymin) * 0.1 if ymax != ymin else 1.0
            self.axes.set_ylim(ymin - margin, ymax + margin)
            self.axes.set_xlim(0, len(y_values))

        self.draw()

    def clear_plot(self):
        self.line.set_data([], [])
        self.axes.relim(xmin=0, xmax=100)
        self.draw()
