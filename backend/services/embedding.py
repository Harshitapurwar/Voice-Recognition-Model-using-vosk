from resemblyzer import VoiceEncoder, preprocess_wav
import os
import numpy as np

encoder = VoiceEncoder()

def get_embedding(audio_path):
    wav = preprocess_wav(audio_path)
    
    embedding = encoder.embed_utterance(wav)
    embedding = embedding / np.linalg.norm(embedding)

    # delete temp file
    if os.path.exists(audio_path):
        os.remove(audio_path)

    return embedding