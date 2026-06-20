"""
helpers.py — MelodyVerse AI
Shared utility functions used by dashboard.py (Flask app).
"""

import os
import glob
import pickle

SONGS_DIR    = "songs"
NOTES_FILE   = "notes.pkl"
MAPPING_FILE = "mapping.pkl"
SEQ_FILE     = "training_sequences.pkl"
HISTORY_FILE = "training_history.pkl"
MODEL_FILE   = "model.h5"
AUDIO_DIR    = os.path.join("static", "audio")

# Song metadata — matches create_songs.py blueprints
SONG_META = {
    "song1.mid":  {"title": "Neon Dusk",       "bpm": 120, "key": "C major"},
    "song2.mid":  {"title": "Midnight Pulse",   "bpm":  90, "key": "A minor"},
    "song3.mid":  {"title": "Solar Drift",      "bpm": 140, "key": "G major"},
    "song4.mid":  {"title": "Cyber Rain",       "bpm":  75, "key": "D dorian"},
    "song5.mid":  {"title": "Aurora",           "bpm": 110, "key": "E minor"},
    "song6.mid":  {"title": "Pixel Sky",        "bpm": 130, "key": "F major"},
    "song7.mid":  {"title": "Deep Signal",      "bpm":  60, "key": "B minor"},
    "song8.mid":  {"title": "Quantum Wave",     "bpm": 155, "key": "D major"},
    "song9.mid":  {"title": "Ghost Protocol",   "bpm":  85, "key": "C minor"},
    "song10.mid": {"title": "Starfall",         "bpm": 100, "key": "A major"},
}


def get_song_list():
    """Return list of dicts with info about each MIDI file in songs/."""
    files = sorted(glob.glob(os.path.join(SONGS_DIR, "*.mid")))
    result = []
    for path in files:
        fname = os.path.basename(path)
        size  = os.path.getsize(path)
        meta  = SONG_META.get(fname, {"title": fname, "bpm": "?", "key": "?"})
        result.append({
            "filename": fname,
            "title":    meta["title"],
            "bpm":      meta["bpm"],
            "key":      meta["key"],
            "size_kb":  round(size / 1024, 2),
            "path":     path,
        })
    return result


def get_dataset_stats():
    """Return quick stats about the preprocessed dataset."""
    stats = {
        "songs":     len(glob.glob(os.path.join(SONGS_DIR, "*.mid"))),
        "notes":     0,
        "vocab":     0,
        "patterns":  0,
        "seq_len":   0,
        "has_model": os.path.exists(MODEL_FILE),
    }
    if os.path.exists(NOTES_FILE):
        with open(NOTES_FILE, "rb") as f:
            notes = pickle.load(f)
        stats["notes"] = len(notes)
    if os.path.exists(MAPPING_FILE):
        with open(MAPPING_FILE, "rb") as f:
            m = pickle.load(f)
        stats["vocab"] = m.get("n_vocab", 0)
    if os.path.exists(SEQ_FILE):
        with open(SEQ_FILE, "rb") as f:
            d = pickle.load(f)
        stats["patterns"] = d.get("n_patterns", 0)
        stats["seq_len"]  = d.get("seq_length",  0)
    return stats


def get_training_history():
    """Return the saved training history dict, or None."""
    if not os.path.exists(HISTORY_FILE):
        return None
    with open(HISTORY_FILE, "rb") as f:
        return pickle.load(f)


def pipeline_status():
    """Return which pipeline steps have been completed."""
    return {
        "songs_created":    len(glob.glob(os.path.join(SONGS_DIR, "*.mid"))) >= 10,
        "notes_extracted":  os.path.exists(NOTES_FILE),
        "model_trained":    os.path.exists(MODEL_FILE),
        "song_generated":   os.path.exists("generated_song.mid"),
    }