# import sounddevice as sd
# from scipy.io.wavfile import write

# sd.default.samplerate = 16000
# sd.default.channels = 1

# def record_audio(filename="storage/temp.wav", duration=4, fs=16000):
#     print("🎤 Speak now...")

#     recording = sd.rec(
#         int(duration * fs),
#         samplerate=fs,
#         channels=1,
#         dtype='int16',
#         device='pulse'
#     )

#     sd.wait()
#     write(filename, fs, recording)

#     print("✅ Recording done")
#     return filename

import sounddevice as sd
from scipy.io.wavfile import write
import os

sd.default.samplerate = 16000
sd.default.channels = 1

def record_audio(filename="storage/temp.wav", duration=5, fs=16000):
    os.makedirs("storage", exist_ok=True)

    print("🎤 Speak now...")

    recording = sd.rec(
        int(duration * fs),
        samplerate=fs,
        channels=1,
        dtype='int16'
    )

    sd.wait()

    write(filename, fs, recording)

    print("✅ Recording done")
    return filename