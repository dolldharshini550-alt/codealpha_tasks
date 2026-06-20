"""
extract_notes.py — MelodyVerse AI
Parses MIDI files, extracts note/chord sequences, and builds training data.
Outputs: notes.pkl, mapping.pkl, training_sequences.pkl
"""

import os
import glob
import pickle
import numpy as np
from music21 import converter, instrument, note, chord, stream

SONGS_DIR    = "songs"
SEQ_LENGTH   = 50          # length of each training window
NOTES_FILE   = "notes.pkl"
MAPPING_FILE = "mapping.pkl"
SEQ_FILE     = "training_sequences.pkl"


# ── 1. Extract raw note/chord tokens from all MIDI files ──────────────────────

def parse_midi(path):
    """Return a list of string tokens (notes + chords) from one MIDI file."""
    tokens = []
    try:
        midi = converter.parse(path)
        parts = instrument.partitionByInstrument(midi)
        elements = parts.parts[0].recurse() if parts else midi.flat.notes
        for el in elements:
            if isinstance(el, note.Note):
                tokens.append(str(el.pitch))
            elif isinstance(el, chord.Chord):
                tokens.append(".".join(str(n) for n in sorted(el.normalOrder)))
    except Exception as exc:
        print(f"  ⚠  Could not parse {path}: {exc}")
    return tokens


def extract_all_notes(songs_dir=SONGS_DIR):
    all_tokens = []
    midi_files = sorted(glob.glob(os.path.join(songs_dir, "*.mid")))
    if not midi_files:
        raise FileNotFoundError(
            f"No MIDI files found in '{songs_dir}/'. "
            "Run  python create_songs.py  first."
        )
    print(f"  Found {len(midi_files)} MIDI files")
    for path in midi_files:
        tokens = parse_midi(path)
        print(f"    {os.path.basename(path):20s}  →  {len(tokens):4d} tokens")
        all_tokens.extend(tokens)
    return all_tokens


# ── 2. Build vocabulary mapping ───────────────────────────────────────────────

def build_mapping(notes):
    vocab = sorted(set(notes))
    note_to_int = {n: i for i, n in enumerate(vocab)}
    int_to_note = {i: n for n, i in note_to_int.items()}
    return note_to_int, int_to_note, vocab


# ── 3. Create fixed-length training sequences ─────────────────────────────────

def create_sequences(notes, note_to_int, seq_length=SEQ_LENGTH):
    n_vocab = len(note_to_int)
    inputs, targets = [], []
    encoded = [note_to_int[n] for n in notes]
    for i in range(len(encoded) - seq_length):
        inputs.append(encoded[i : i + seq_length])
        targets.append(encoded[i + seq_length])

    n_patterns = len(inputs)
    # Normalize inputs to [0, 1]
    X = np.array(inputs, dtype=np.float32) / float(n_vocab)
    y = np.array(targets, dtype=np.int32)
    return X, y, n_patterns


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("\n🔍  MelodyVerse AI — Note Extractor")
    print("=" * 45)

    # Step 1 — parse MIDIs
    print("\n[1/3] Parsing MIDI files …")
    notes = extract_all_notes()
    print(f"\n  Total tokens: {len(notes)}")
    print(f"  Unique tokens: {len(set(notes))}")

    with open(NOTES_FILE, "wb") as f:
        pickle.dump(notes, f)
    print(f"  → Saved {NOTES_FILE}")

    # Step 2 — vocabulary
    print("\n[2/3] Building vocabulary mapping …")
    note_to_int, int_to_note, vocab = build_mapping(notes)
    mapping = {
        "note_to_int": note_to_int,
        "int_to_note": int_to_note,
        "vocab": vocab,
        "n_vocab": len(vocab),
    }
    with open(MAPPING_FILE, "wb") as f:
        pickle.dump(mapping, f)
    print(f"  Vocabulary size: {len(vocab)}")
    print(f"  → Saved {MAPPING_FILE}")

    # Step 3 — sequences
    print("\n[3/3] Creating training sequences …")
    X, y, n_patterns = create_sequences(notes, note_to_int)
    seq_data = {
        "X": X,
        "y": y,
        "n_patterns": n_patterns,
        "seq_length": SEQ_LENGTH,
        "n_vocab": len(vocab),
    }
    with open(SEQ_FILE, "wb") as f:
        pickle.dump(seq_data, f)
    print(f"  Patterns: {n_patterns}")
    print(f"  Input shape: {X.shape}")
    print(f"  → Saved {SEQ_FILE}")

    print("\n✅  Preprocessing complete!\n")


if __name__ == "__main__":
    main()