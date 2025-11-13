import time
import threading
from pynput.mouse import Controller, Button
from pynput.keyboard import Listener, Key, KeyCode
import tkinter as tk
from tkinter import messagebox
import sys

# --- Global Configuration & State Variables ---
TOGGLE_KEY = None
TOGGLE_CHAR = ''
EXIT_KEY = Key.esc  # Use the Escape key as a secondary exit method

CLICKS_PER_SECOND = 1  # Number of clicks to perform per second
CLICK_INTERVAL = 1     # Interval in seconds between click bursts
TOTAL_CLICKS = 0       # 0 means infinite clicks

# --- State Variables ---
clicking = False
clicks_done = 0
remaining_time = CLICK_INTERVAL
mouse = Controller()
app_listener = None  # To hold the listener object

# --- GUI Element Placeholders ---
root = None
status_label = None
timer_label = None
clicks_label = None

def update_timer_display():
    """Continuously updates the timer and click count labels in the main GUI."""
    if root and root.winfo_exists():
        if clicking:
            timer_label.config(text=f"{remaining_time:.1f}s")
        else:
            timer_label.config(text="--s")

        if TOTAL_CLICKS > 0:
            clicks_label.config(text=f"{clicks_done}/{TOTAL_CLICKS}")
        else:
            clicks_label.config(text=f"Clicks: {clicks_done}")

        # Schedule this function to run again after 100ms for smoother updates
        root.after(100, update_timer_display)

def clicker():
    """The core clicking logic running in a separate thread."""
    global remaining_time, clicking, clicks_done

    while True:
        if clicking and (TOTAL_CLICKS == 0 or clicks_done < TOTAL_CLICKS):
            # Countdown for the interval
            start_time = time.time()
            end_time = start_time + CLICK_INTERVAL
            clicks_to_do = min(CLICKS_PER_SECOND, TOTAL_CLICKS - clicks_done) if TOTAL_CLICKS > 0 else CLICKS_PER_SECOND

            # Perform clicks within the interval
            if clicks_to_do > 0:
                click_interval = 1.0 / CLICKS_PER_SECOND  # Time between individual clicks
                for _ in range(clicks_to_do):
                    if not clicking or (TOTAL_CLICKS > 0 and clicks_done >= TOTAL_CLICKS):
                        break
                    mouse.click(Button.left, 1)
                    clicks_done += 1
                    print(f"Clicked! ({clicks_done}/{'∞' if TOTAL_CLICKS == 0 else TOTAL_CLICKS})")
                    # Sleep to maintain clicks per second rate
                    time.sleep(click_interval)
            
            # Update remaining time
            elapsed = time.time() - start_time
            remaining_time = max(0, CLICK_INTERVAL - elapsed)
            
            # Wait until the end of the interval
            while time.time() < end_time and clicking and (TOTAL_CLICKS == 0 or clicks_done < TOTAL_CLICKS):
                remaining_time = end_time - time.time()
                time.sleep(0.01)  # Small sleep to prevent high CPU usage
        else:
            # Reset timer when not clicking or finished
            remaining_time = CLICK_INTERVAL
            time.sleep(0.1)  # Prevent high CPU usage when idle

def on_key_press(key):
    """Handles key presses for toggling the clicker and exiting the app."""
    global clicking, clicks_done

    if key == TOGGLE_KEY:
        # If finished, reset the counter to allow restarting
        if not clicking and TOTAL_CLICKS != 0 and clicks_done >= TOTAL_CLICKS:
            clicks_done = 0

        clicking = not clicking
        
        # When turning off manually, reset the countdown timer
        if not clicking:
            global remaining_time
            remaining_time = CLICK_INTERVAL

        if root:
            # Schedule the GUI update to happen in the main thread
            root.after(0, update_gui_status)
    
    # Check if the pressed key is the exit key
    elif key == EXIT_KEY:
        exit_application()
        return False  # Stop the listener

def update_gui_status():
    """Updates the main window's status label and color based on the current state."""
    if not root or not root.winfo_exists():
        return

    if TOTAL_CLICKS != 0 and clicks_done >= TOTAL_CLICKS:
        status_label.config(text="Finished", bg="#4682B4")  # Steel Blue
        timer_label.config(text="--s")
    elif clicking:
        status_label.config(text="Running", bg="#66CDAA")  # Medium Aquamarine
    else:
        # Dynamically show the user-defined toggle key
        status_label.config(text=f"Off (Press '{TOGGLE_CHAR}')", bg="#FA8072")  # Salmon
        timer_label.config(text="--s")

def exit_application():
    """Cleanly closes the GUI and stops background threads."""
    print("Exit command received. Closing application.")
    # Stop the listener thread
    if app_listener and app_listener.is_alive():
        app_listener.stop()
    # Destroy the main tkinter window
    if root:
        root.destroy()
    # A more forceful exit in case threads are still hanging
    sys.exit()

def start_threads():
    """Starts the background threads for the clicker logic and keyboard listener."""
    global app_listener
    click_thread = threading.Thread(target=clicker, daemon=True)
    click_thread.start()

    app_listener = Listener(on_press=on_key_press)
    app_listener.start()

def create_main_window():
    """Creates and configures the main status GUI window."""
    global root, status_label, timer_label, clicks_label, remaining_time

    root = tk.Tk()
    root.title("Clicker Status")
    
    remaining_time = CLICK_INTERVAL

    # Configure window size and position
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    window_width = 160
    window_height = 90
    x_pos = screen_width - window_width - 10
    y_pos = screen_height - window_height - 40
    root.geometry(f"{window_width}x{window_height}+{x_pos}+{y_pos}")

    # --- Status Label ---
    status_label = tk.Label(root, text="Off", fg="white", font=("Arial", 10, "bold"))
    status_label.pack(fill="x")
    
    # --- Info Frame (Timer and Clicks) ---
    info_frame = tk.Frame(root, bg="#333333")
    info_frame.pack(fill="both", expand=True)

    timer_label = tk.Label(info_frame, text=f"{remaining_time}s", bg="#333333", fg="white", font=("Arial", 10))
    timer_label.pack(side="left", fill="both", expand=True, padx=5)

    clicks_label = tk.Label(info_frame, text="0/0", bg="#333333", fg="white", font=("Arial", 10))
    clicks_label.pack(side="right", fill="both", expand=True, padx=5)

    # --- Exit Button ---
    exit_button = tk.Button(
        root, 
        text="Exit", 
        command=exit_application, 
        bg="#D22B2B",  # A noticeable red color
        fg="white", 
        font=("Arial", 8, "bold"),
        relief="flat"  # A more modern button look
    )
    exit_button.pack(fill="x", side="bottom", ipady=2)

    root.overrideredirect(True)  # Remove window borders
    root.attributes("-topmost", True)  # Keep window on top
    # Set protocol for window manager close button (though it's hidden)
    root.protocol("WM_DELETE_WINDOW", exit_application)

    update_gui_status()  # Set initial state
    update_timer_display()  # Start the recurring GUI updater

    root.mainloop()

def start_application(setup_window, interval_entry, clicks_per_sec_entry, total_clicks_entry, key_entry):
    """Reads settings from the setup GUI, validates them, and starts the main app."""
    global CLICK_INTERVAL, CLICKS_PER_SECOND, TOTAL_CLICKS, TOGGLE_KEY, TOGGLE_CHAR

    # Get values from entries
    interval_str = interval_entry.get()
    clicks_per_sec_str = clicks_per_sec_entry.get()
    total_clicks_str = total_clicks_entry.get().strip()
    toggle_char_input = key_entry.get()

    # --- Validation ---
    if not interval_str or not clicks_per_sec_str or not total_clicks_str or not toggle_char_input:
        messagebox.showerror("Invalid Input", "All fields are required. Please fill them out.")
        return

    try:
        interval = float(interval_str)
        if interval <= 0:
            messagebox.showerror("Invalid Input", "Click interval must be a positive number.")
            return
    except ValueError:
        messagebox.showerror("Invalid Input", "Interval must be a valid number.")
        return

    try:
        clicks_per_sec = int(clicks_per_sec_str)
        if clicks_per_sec <= 0:
            messagebox.showerror("Invalid Input", "Clicks per second must be a positive number.")
            return
    except ValueError:
        messagebox.showerror("Invalid Input", "Clicks per second must be a valid number.")
        return

    # Validate total clicks input (can be 'infinite' or a number)
    if total_clicks_str.lower() == 'infinite':
        total_clicks = 0  # 0 represents infinite clicks
    else:
        try:
            total_clicks = int(total_clicks_str)
            if total_clicks < 0:
                messagebox.showerror("Invalid Input", "Total Clicks cannot be negative.")
                return
        except ValueError:
            messagebox.showerror("Invalid Input", "Total Clicks must be a valid number or the word 'infinite'.")
            return

    # Validate toggle key
    if len(toggle_char_input) != 1:
        messagebox.showerror("Invalid Input", "Toggle key must be a single character.")
        return
        
    # --- Set global configuration ---
    CLICK_INTERVAL = interval
    CLICKS_PER_SECOND = clicks_per_sec
    TOTAL_CLICKS = total_clicks
    TOGGLE_CHAR = toggle_char_input.lower()
    TOGGLE_KEY = KeyCode.from_char(TOGGLE_CHAR)

    setup_window.destroy()

    start_threads()
    create_main_window()

def run_setup_gui():
    """Creates and displays the initial setup window."""
    setup_root = tk.Tk()
    setup_root.title("Auto Clicker Setup")

    window_width = 350
    window_height = 200
    screen_width = setup_root.winfo_screenwidth()
    screen_height = setup_root.winfo_screenheight()
    center_x = int(screen_width/2 - window_width / 2)
    center_y = int(screen_height/2 - window_height / 2)
    setup_root.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
    setup_root.resizable(False, False)

    frame = tk.Frame(setup_root, padx=15, pady=15)
    frame.pack(expand=True, fill="both")

    tk.Label(frame, text="Click every (seconds):").grid(row=0, column=0, sticky="w", pady=5)
    interval_entry = tk.Entry(frame, width=20)
    interval_entry.grid(row=0, column=1, sticky="w")

    tk.Label(frame, text="Clicks per second:").grid(row=1, column=0, sticky="w", pady=5)
    clicks_per_sec_entry = tk.Entry(frame, width=20)
    clicks_per_sec_entry.grid(row=1, column=1, sticky="w")

    tk.Label(frame, text="Total Clicks ('infinite' or number):").grid(row=2, column=0, sticky="w", pady=5)
    total_clicks_entry = tk.Entry(frame, width=20)
    total_clicks_entry.grid(row=2, column=1, sticky="w")

    tk.Label(frame, text="Toggle Key:").grid(row=3, column=0, sticky="w", pady=5)
    key_entry = tk.Entry(frame, width=20)
    key_entry.grid(row=3, column=1, sticky="w")

    start_button = tk.Button(
        frame,
        text="Start Clicker",
        command=lambda: start_application(setup_window=setup_root, 
                                       interval_entry=interval_entry, 
                                       clicks_per_sec_entry=clicks_per_sec_entry, 
                                       total_clicks_entry=total_clicks_entry, 
                                       key_entry=key_entry)
    )
    start_button.grid(row=4, columnspan=2, pady=10)

    setup_root.mainloop()

# --- Main Execution ---
if __name__ == "__main__":
    run_setup_gui()