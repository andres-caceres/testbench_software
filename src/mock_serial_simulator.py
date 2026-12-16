import time
import random
import serial
import threading

# Configuration matching the firmware specs
BAUD_RATE = 115200
PORT = "COM1"  # Adjust as needed, or use a virtual port like com0com

# States we will cycle through for testing
STATES = ["STATE_IDLE_MENU", "STATE_READY_TO_START", "STATE_RUN_TEST", "STATE_TEST_COMPLETE", "STATE_FAULT_STOP"]

def simulate_serial():
    """
    Simulates the ESP32 serial output.
    Format: sc:STATE,rpm:VALUE,thrust_kg:VALUE,current_a:VALUE,temp_c:VALUE,vibration:VALUE
    """
    print(f"Starting simulation on {PORT}...")
    try:
        # We use a mock approach here by printing to a 'virtual' line or
        # just providing a loop that could be hooked into the SerialWorker's logic.
        # Since we can't easily create a virtual serial port in this environment,
        # I will provide a script that the user can run to generate data,
        # but for now, I'll focus on a 'Mock' mode in the app.

        # However, to test the ACTUAL SerialWorker, I'll create a script
        # that writes to a file which the SerialWorker can read,
        # or just simulate the internal logic of _parse_line.
        pass
    except Exception as e:
        print(f"Simulation error: {e}")

if __name__ == "__main__":
    print("Mock Serial Simulator: To test without hardware, we will use a 'Mock' mode in main.py.")
    print("Please let me know if you'd like me to implement a MockSerialWorker class.")
