
import tkinter as tk
from tkinter import filedialog, messagebox
import speech_recognition as sr
import sounddevice as sd
import soundfile as sf
import numpy as np
import threading

# Create main application window
root = tk.Tk()
root.title("Speech-to-Text Converter")
root.geometry("750x550")
root.configure(bg="#eef2f7")

recognizer = sr.Recognizer()

# Heading
heading = tk.Label(
    root,
    text="Speech-to-Text Converter",
    font=("Arial", 22, "bold"),
    bg="#eef2f7",
    fg="#243b55"
)
heading.pack(pady=20)

# Instructions
instructions = tk.Label(
    root,
    text="Convert your voice into text using online speech recognition",
    font=("Arial", 11),
    bg="#eef2f7"
)
instructions.pack(pady=5)

# Text area
text_area = tk.Text(
    root,
    height=12,
    width=75,
    font=("Arial", 12),
    wrap=tk.WORD
)
text_area.pack(pady=15)

status = tk.Label(
    root,
    text="Status: Ready",
    font=("Arial", 10),
    bg="#eef2f7",
    fg="green"
)
status.pack(pady=5)


def update_status(message):
    root.after(0, lambda: status.config(text="Status: " + message))


def recognize_audio(audio_data, sample_rate):
    try:
        audio_data = np.asarray(audio_data, dtype=np.float32)
        audio_data = np.clip(audio_data, -1.0, 1.0)

        audio = sr.AudioData(
            (audio_data * 32767).astype(np.int16).tobytes(),
            sample_rate,
            2
        )

        text = recognizer.recognize_google(audio)
        root.after(0, lambda: text_area.insert(tk.END, text + "\n"))
        update_status("Speech converted successfully")

    except sr.UnknownValueError:
        update_status("Could not understand the speech")
    except sr.RequestError:
        update_status("Internet or recognition service error")
    except Exception as error:
        update_status(str(error))


def record_voice():
    try:
        update_status("Recording for 5 seconds... Speak now!")
        recording = sd.rec(
            int(5 * 16000),
            samplerate=16000,
            channels=1,
            dtype="float32"
        )
        sd.wait()
        update_status("Processing speech...")
        recognize_audio(recording.flatten(), 16000)

    except Exception as error:
        update_status("Microphone error: " + str(error))


def start_recording():
    threading.Thread(target=record_voice, daemon=True).start()


def upload_audio():
    file_path = filedialog.askopenfilename(
        filetypes=[
            ("Audio Files", "*.wav"),
            ("All Files", "*.*")
        ]
    )

    if not file_path:
        return

    try:
        update_status("Processing audio file...")
        audio_data, sample_rate = sf.read(file_path)

        if audio_data.ndim > 1:
            audio_data = audio_data.mean(axis=1)

        recognize_audio(audio_data, sample_rate)

    except Exception as error:
        update_status("File error: " + str(error))


def clear_text():
    text_area.delete("1.0", tk.END)
    update_status("Text cleared")


def save_text():
    content = text_area.get("1.0", tk.END).strip()

    if not content:
        messagebox.showwarning("Warning", "There is no text to save.")
        return

    file_path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text Files", "*.txt")]
    )

    if file_path:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(content)

        messagebox.showinfo("Success", "Transcription saved successfully!")


# Buttons
button_frame = tk.Frame(root, bg="#eef2f7")
button_frame.pack(pady=15)

tk.Button(
    button_frame,
    text="Record Voice",
    command=start_recording,
    width=15,
    bg="#2878b5",
    fg="white"
).grid(row=0, column=0, padx=8)

tk.Button(
    button_frame,
    text="Upload Audio",
    command=upload_audio,
    width=15,
    bg="#2878b5",
    fg="white"
).grid(row=0, column=1, padx=8)

tk.Button(
    button_frame,
    text="Save Text",
    command=save_text,
    width=15,
    bg="#218838",
    fg="white"
).grid(row=0, column=2, padx=8)

tk.Button(
    button_frame,
    text="Clear Text",
    command=clear_text,
    width=15,
    bg="#c0392b",
    fg="white"
).grid(row=0, column=3, padx=8)

root.mainloop()
