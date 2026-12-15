
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import speech_recognition as sr
import sounddevice as sd
import soundfile as sf
import numpy as np
import pandas as pd
import threading
import json
import os
from datetime import datetime
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ---------------- CONFIGURATION ----------------

APP_TITLE = "Smart Speech Recognition System"
HISTORY_FILE = "transcription_history.json"

LANGUAGES = {
    "English": "en-US",
    "Tamil": "ta-IN",
    "Hindi": "hi-IN",
    "Malayalam": "ml-IN",
    "Telugu": "te-IN",
    "French": "fr-FR",
    "German": "de-DE",
    "Spanish": "es-ES"
}

recognizer = sr.Recognizer()
history = []
current_audio = None
current_rate = 16000
is_recording = False

# ---------------- LOAD HISTORY ----------------

if os.path.exists(HISTORY_FILE):
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            history = json.load(file)
    except (json.JSONDecodeError, OSError):
        history = []

# ---------------- MAIN WINDOW ----------------

root = tk.Tk()
root.title(APP_TITLE)
root.geometry("1050x720")
root.minsize(900, 650)
root.configure(bg="#eef2f7")

style = ttk.Style()
style.theme_use("clam")
style.configure("TNotebook.Tab", padding=[18, 9])
style.configure("Treeview", rowheight=28)

# ---------------- HEADER ----------------

header = tk.Frame(root, bg="#172b4d", height=90)
header.pack(fill="x")
header.pack_propagate(False)

tk.Label(
    header,
    text="SMART SPEECH RECOGNITION SYSTEM",
    font=("Arial", 20, "bold"),
    bg="#172b4d",
    fg="white"
).pack(pady=(18, 3))

tk.Label(
    header,
    text="AI-Powered Speech Transcription and Analytics",
    font=("Arial", 10),
    bg="#172b4d",
    fg="#cbd5e1"
).pack()

# ---------------- NOTEBOOK ----------------

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=18, pady=15)

dashboard = tk.Frame(notebook, bg="#eef2f7")
history_page = tk.Frame(notebook, bg="#eef2f7")
analytics_page = tk.Frame(notebook, bg="#eef2f7")

notebook.add(dashboard, text="Dashboard")
notebook.add(history_page, text="History")
notebook.add(analytics_page, text="Analytics")

# ---------------- DASHBOARD ----------------

tk.Label(
    dashboard,
    text="Speech Transcription",
    font=("Arial", 17, "bold"),
    bg="#eef2f7",
    fg="#172b4d"
).pack(anchor="w", pady=(5, 12))

controls = tk.Frame(dashboard, bg="#eef2f7")
controls.pack(fill="x", pady=5)

tk.Label(
    controls,
    text="Recognition Language:",
    font=("Arial", 10, "bold"),
    bg="#eef2f7"
).pack(side="left", padx=5)

language_var = tk.StringVar(value="English")

ttk.Combobox(
    controls,
    textvariable=language_var,
    values=list(LANGUAGES.keys()),
    state="readonly",
    width=16
).pack(side="left", padx=8)

tk.Label(
    controls,
    text="Recording Duration (seconds):",
    font=("Arial", 10),
    bg="#eef2f7"
).pack(side="left", padx=(20, 5))

duration_var = tk.StringVar(value="5")
tk.Entry(
    controls,
    textvariable=duration_var,
    width=6
).pack(side="left")

# ---------------- TEXT AREA ----------------

tk.Label(
    dashboard,
    text="Recognized Text",
    font=("Arial", 11, "bold"),
    bg="#eef2f7"
).pack(anchor="w", pady=(15, 5))

text_area = tk.Text(
    dashboard,
    height=13,
    font=("Arial", 12),
    wrap="word",
    relief="solid",
    bd=1,
    padx=10,
    pady=10
)
text_area.pack(fill="both", expand=True)

# ---------------- STATUS ----------------

status_var = tk.StringVar(value="Ready")

status_label = tk.Label(
    dashboard,
    textvariable=status_var,
    font=("Arial", 10, "bold"),
    bg="#eef2f7",
    fg="#16803c"
)
status_label.pack(anchor="w", pady=8)


def update_status(message):
    root.after(
        0,
        lambda: status_var.set(message)
    )


# ---------------- HISTORY STORAGE ----------------

def save_history(text):
    entry = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "language": language_var.get(),
        "text": text,
        "words": len(text.split()),
        "characters": len(text)
    }

    history.append(entry)

    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as file:
            json.dump(history, file, indent=4, ensure_ascii=False)
    except OSError as error:
        update_status("History save error: " + str(error))
        return

    root.after(0, refresh_history)
    root.after(0, update_analytics)


# ---------------- TRANSCRIPTION ----------------

def process_audio(audio_data, sample_rate, selected_language):
    try:
        audio_data = np.asarray(audio_data, dtype=np.float32)

        if audio_data.size == 0:
            update_status("Audio file is empty")
            return

        audio_data = np.nan_to_num(audio_data)
        audio_data = np.clip(audio_data, -1.0, 1.0)

        pcm_data = (audio_data * 32767).astype(np.int16)

        audio = sr.AudioData(
            pcm_data.tobytes(),
            sample_rate,
            2
        )

        update_status("Connecting to speech recognition service...")

        result = recognizer.recognize_google(
            audio,
            language=selected_language
        )

        command = result.strip().lower()

        if command == "clear text":
            root.after(0, clear_text)
            update_status("Voice command executed: Text cleared")
            return

        if command == "save transcription":
            root.after(0, save_text)
            update_status("Voice command detected")
            return

        root.after(
            0,
            lambda: text_area.insert(tk.END, result + "\n\n")
        )

        save_history(result)
        update_status("Transcription completed successfully!")

    except sr.UnknownValueError:
        update_status("Speech could not be understood")

    except sr.RequestError as error:
        update_status("Recognition service error: " + str(error))

    except Exception as error:
        update_status("Error: " + str(error))


# ---------------- LIVE RECORDING ----------------

def record_voice():
    global current_audio, current_rate, is_recording

    try:
        duration = float(duration_var.get())

        if duration <= 0 or duration > 120:
            update_status("Enter duration between 1 and 120 seconds")
            return

        current_rate = 16000
        is_recording = True

        update_status("Recording... Please speak!")

        recording = sd.rec(
            int(duration * current_rate),
            samplerate=current_rate,
            channels=1,
            dtype="float32"
        )

        sd.wait()

        current_audio = recording.flatten()
        is_recording = False

        update_status("Recording finished. Processing...")

        selected_language = LANGUAGES[language_var.get()]

        process_audio(
            current_audio,
            current_rate,
            selected_language
        )

    except ValueError:
        is_recording = False
        update_status("Enter a valid recording duration")

    except Exception as error:
        is_recording = False
        update_status("Microphone error: " + str(error))


def start_recording():
    if is_recording:
        return

    threading.Thread(
        target=record_voice,
        daemon=True
    ).start()


# ---------------- AUDIO UPLOAD ----------------

def upload_audio():
    global current_audio, current_rate

    file_path = filedialog.askopenfilename(
        filetypes=[("WAV Audio", "*.wav")]
    )

    if not file_path:
        return

    selected_language = LANGUAGES[language_var.get()]

    def load_file():
        global current_audio, current_rate

        try:
            audio_data, sample_rate = sf.read(file_path)

            if audio_data.ndim > 1:
                audio_data = audio_data.mean(axis=1)

            current_audio = np.asarray(
                audio_data,
                dtype=np.float32
            )
            current_rate = sample_rate

            update_status("Audio uploaded. Processing...")

            process_audio(
                current_audio,
                current_rate,
                selected_language
            )

        except Exception as error:
            update_status("Audio upload error: " + str(error))

    threading.Thread(
        target=load_file,
        daemon=True
    ).start()


# ---------------- AUDIO PLAYBACK ----------------

def play_audio():
    if current_audio is None:
        messagebox.showwarning(
            "Audio",
            "Record or upload audio first."
        )
        return

    try:
        sd.play(current_audio, current_rate)
        update_status("Playing audio...")
    except Exception as error:
        update_status("Playback error: " + str(error))


def stop_audio():
    sd.stop()
    update_status("Audio playback stopped")


# ---------------- TEXT COMMANDS ----------------

def clear_text():
    text_area.delete("1.0", tk.END)
    update_status("Text cleared")


def save_text():
    content = text_area.get("1.0", tk.END).strip()

    if not content:
        messagebox.showwarning(
            "Warning",
            "No text available to save."
        )
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text Files", "*.txt")]
    )

    if path:
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(content)

            messagebox.showinfo(
                "Success",
                "Transcription saved successfully!"
            )
        except OSError as error:
            messagebox.showerror("Save Error", str(error))


def export_csv():
    if not history:
        messagebox.showwarning(
            "Warning",
            "No history available."
        )
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv")]
    )

    if path:
        try:
            pd.DataFrame(history).to_csv(
                path,
                index=False,
                encoding="utf-8-sig"
            )

            messagebox.showinfo(
                "Success",
                "CSV exported successfully!"
            )
        except Exception as error:
            messagebox.showerror("Export Error", str(error))


# ---------------- BUTTONS ----------------

button_frame = tk.Frame(dashboard, bg="#eef2f7")
button_frame.pack(pady=12)

buttons = [
    ("Record Voice", start_recording),
    ("Upload WAV", upload_audio),
    ("Play Audio", play_audio),
    ("Stop Audio", stop_audio),
    ("Save TXT", save_text),
    ("Clear Text", clear_text)
]

for index, (label, action) in enumerate(buttons):
    tk.Button(
        button_frame,
        text=label,
        command=action,
        font=("Arial", 9, "bold"),
        bg="#2878b5" if index < 4 else "#218838",
        fg="white",
        width=13,
        relief="flat",
        padx=5,
        pady=8
    ).grid(row=0, column=index, padx=4)


# ---------------- HISTORY PAGE ----------------

tk.Label(
    history_page,
    text="Transcription History",
    font=("Arial", 18, "bold"),
    bg="#eef2f7",
    fg="#172b4d"
).pack(anchor="w", pady=15)

columns = (
    "date",
    "language",
    "words",
    "characters",
    "text"
)

tree = ttk.Treeview(
    history_page,
    columns=columns,
    show="headings",
    height=16
)

headings = {
    "date": "Date and Time",
    "language": "Language",
    "words": "Words",
    "characters": "Characters",
    "text": "Transcription"
}

widths = {
    "date": 145,
    "language": 90,
    "words": 65,
    "characters": 85,
    "text": 430
}

for column in columns:
    tree.heading(column, text=headings[column])
    tree.column(
        column,
        width=widths[column],
        anchor="w"
    )

tree.pack(fill="both", expand=True, padx=8, pady=8)


def refresh_history():
    for item in tree.get_children():
        tree.delete(item)

    for entry in history:
        tree.insert(
            "",
            "end",
            values=(
                entry["date"],
                entry["language"],
                entry["words"],
                entry["characters"],
                entry["text"]
            )
        )


tk.Button(
    history_page,
    text="Export History to CSV",
    command=export_csv,
    bg="#218838",
    fg="white",
    font=("Arial", 10, "bold"),
    padx=15,
    pady=8
).pack(pady=10)


# ---------------- ANALYTICS PAGE ----------------

tk.Label(
    analytics_page,
    text="Speech Analytics Dashboard",
    font=("Arial", 18, "bold"),
    bg="#eef2f7",
    fg="#172b4d"
).pack(anchor="w", pady=15)

stats_frame = tk.Frame(analytics_page, bg="#eef2f7")
stats_frame.pack(fill="x", pady=15)

total_transcriptions = tk.StringVar()
total_words = tk.StringVar()
total_characters = tk.StringVar()


def create_stat_card(parent, title, variable):
    card = tk.Frame(
        parent,
        bg="white",
        bd=1,
        relief="solid"
    )
    card.pack(
        side="left",
        expand=True,
        fill="x",
        padx=8
    )

    tk.Label(
        card,
        text=title,
        font=("Arial", 10, "bold"),
        bg="white",
        fg="#64748b"
    ).pack(pady=(15, 5))

    tk.Label(
        card,
        textvariable=variable,
        font=("Arial", 23, "bold"),
        bg="white",
        fg="#2878b5"
    ).pack(pady=(0, 15))


create_stat_card(
    stats_frame,
    "Total Transcriptions",
    total_transcriptions
)

create_stat_card(
    stats_frame,
    "Total Words",
    total_words
)

create_stat_card(
    stats_frame,
    "Total Characters",
    total_characters
)

chart_frame = tk.Frame(
    analytics_page,
    bg="#eef2f7"
)
chart_frame.pack(
    fill="both",
    expand=True,
    padx=10,
    pady=10
)

figure = Figure(figsize=(7, 3.2), dpi=100)
axis = figure.add_subplot(111)

canvas = FigureCanvasTkAgg(
    figure,
    master=chart_frame
)

canvas.get_tk_widget().pack(
    fill="both",
    expand=True
)


def update_analytics():
    count = len(history)

    words = sum(
        item["words"] for item in history
    )

    characters = sum(
        item["characters"] for item in history
    )

    total_transcriptions.set(str(count))
    total_words.set(str(words))
    total_characters.set(str(characters))

    axis.clear()

    if history:
        labels = [
            "Transcription " + str(i + 1)
            for i in range(len(history))
        ]

        values = [
            item["words"] for item in history
        ]

        axis.bar(labels, values)
        axis.set_title("Words per Transcription")
        axis.set_ylabel("Number of Words")
        axis.tick_params(
            axis="x",
            rotation=25
        )
    else:
        axis.text(
            0.5,
            0.5,
            "No transcription data available",
            ha="center",
            va="center"
        )
        axis.set_axis_off()

    figure.tight_layout()
    canvas.draw()


# ---------------- START APPLICATION ----------------

refresh_history()
update_analytics()

root.mainloop()
