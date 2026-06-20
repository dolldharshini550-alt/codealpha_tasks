"""
compose_music.py — MelodyVerse AI
Loads the trained model and generates 300 notes, saved as generated_song.mid.
"""

import os
import pickle
import random
import numpy as np
from music21 import stream, note, chord, instrument, tempo

MODEL_FILE   = "model.h5"
MAPPING_FILE = "mapping.pkl"
SEQ_FILE     = "training_sequences.pkl"
OUTPUT_FILE  = "generated_song.mid"
NUM_NOTES    = 300
TEMPERATURE  = 1.0          # >1 more random, <1 more deterministic


def load_artefacts():
    """Load model, mapping, and a random seed sequence."""
    missing = [f for f in [MODEL_FILE, MAPPING_FILE, SEQ_FILE] if not os.path.exists(f)]
    if missing:
        raise FileNotFoundError(
            f"Missing: {missing}. "
            "Run  python train_network.py  first."
        )

    import tensorflow as tf
    model = tf.keras.models.load_model(MODEL_FILE)

    with open(MAPPING_FILE, "rb") as f:
        mapping = pickle.load(f)

    with open(SEQ_FILE, "rb") as f:
        seq_data = pickle.load(f)

    return model, mapping, seq_data


def sample_with_temperature(probs, temperature=TEMPERATURE):
    """Sample an index from a probability distribution with temperature scaling."""
    probs = np.array(probs, dtype=np.float64)
    probs = np.log(probs + 1e-10) / temperature
    probs = np.exp(probs - np.max(probs))
    probs /= probs.sum()
    return np.random.choice(len(probs), p=probs)


def generate_notes(model, mapping, seq_data, num_notes=NUM_NOTES):
    """Generate a sequence of note tokens using the trained model."""
    n_vocab     = mapping["n_vocab"]
    int_to_note = mapping["int_to_note"]
    seq_len     = seq_data["seq_length"]
    X           = seq_data["X"]

    # Pick a random seed sequence from the training data
    start_idx    = random.randint(0, len(X) - 1)
    seed         = list(np.round(X[start_idx] * n_vocab).astype(int))
    seed         = [max(0, min(n_vocab - 1, s)) for s in seed]

    generated = []
    current_seq = seed.copy()

    print(f"  Seed sequence length : {len(current_seq)}")
    print(f"  Generating {num_notes} notes …")

    for step in range(num_notes):
        inp = np.array([current_seq[-seq_len:]], dtype=np.int32)
        preds = model.predict(inp, verbose=0)[0]
        idx = sample_with_temperature(preds)
        token = int_to_note.get(idx, "C4")
        generated.append(token)
        current_seq.append(idx)

        if (step + 1) % 50 == 0:
            print(f"  … {step + 1}/{num_notes} notes generated")

    return generated


def tokens_to_midi(tokens, output_path=OUTPUT_FILE):
    """Convert string tokens (notes + chords) into a MIDI file."""
    s = stream.Score()
    s.insert(0, tempo.MetronomeMark(number=100))

    melody_part = stream.Part()
    melody_part.insert(0, instrument.Piano())

    offset = 0.0
    dur_choices = [0.5, 0.5, 1.0, 1.0, 1.5, 2.0]

    for token in tokens:
        dur = random.choice(dur_choices)
        try:
            if "." in token:
                # chord token: "0.4.7"
                pitches = [int(p) for p in token.split(".")]
                c = chord.Chord(pitches)
                c.duration.quarterLength = dur
                c.offset = offset
                melody_part.insert(offset, c)
            else:
                # single note token: "C4", "G#5", …
                n = note.Note(token)
                n.duration.quarterLength = dur
                n.offset = offset
                melody_part.insert(offset, n)
        except Exception:
            # Fallback: middle C
            n = note.Note("C4")
            n.duration.quarterLength = 0.5
            n.offset = offset
            melody_part.insert(offset, n)

        offset += dur

    s.append(melody_part)
    s.write("midi", fp=output_path)
    print(f"  → Saved to {output_path}")


def main():
    print("\n🎼  MelodyVerse AI — Music Composer")
    print("=" * 45)

    print("\n[1/3] Loading artefacts …")
    model, mapping, seq_data = load_artefacts()
    print(f"  Model    : {MODEL_FILE}")
    print(f"  Vocab    : {mapping['n_vocab']}")

    print("\n[2/3] Generating notes …")
    tokens = generate_notes(model, mapping, seq_data)
    print(f"  Generated {len(tokens)} tokens")

    print("\n[3/3] Writing MIDI …")
    tokens_to_midi(tokens)

    print("\n✅  Composition complete!\n")


if __name__ == "__main__":
    main()