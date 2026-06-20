"""
create_songs.py — MelodyVerse AI
Procedurally generates 10 short MIDI songs to seed the training dataset.
No external downloads required — every song is synthesized on the fly
from a scale + chord-progression + rhythm recipe defined below.

Run:  python create_songs.py
Output: songs/song1.mid … songs/song10.mid
"""

import os
import random
from music21 import stream, note, chord, tempo, instrument, meter, key as m21key

SONGS_DIR = "songs"

# ── Scale recipes (semitone intervals from root) ───────────────────────────
SCALES = {
    "major":        [0, 2, 4, 5, 7, 9, 11],
    "minor":        [0, 2, 3, 5, 7, 8, 10],
    "dorian":       [0, 2, 3, 5, 7, 9, 10],
    "mixolydian":   [0, 2, 4, 5, 7, 9, 10],
    "pentatonic":   [0, 2, 4, 7, 9],
    "harmonic_min": [0, 2, 3, 5, 7, 8, 11],
}

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# ── 10 distinct song blueprints ─────────────────────────────────────────────
# Each: (root_note, octave, scale_name, bpm, time_sig, chord_degree_progression,
#        rhythm_pool, motif_length, key_label_for_metadata)
BLUEPRINTS = [
    {"file": "song1.mid",  "root": "C", "octave": 4, "scale": "major",       "bpm": 120, "ts": "4/4", "prog": [0, 3, 4, 0],    "key_label": "C major"},
    {"file": "song2.mid",  "root": "A", "octave": 3, "scale": "minor",       "bpm": 90,  "ts": "4/4", "prog": [0, 5, 3, 4],    "key_label": "A minor"},
    {"file": "song3.mid",  "root": "G", "octave": 4, "scale": "major",       "bpm": 140, "ts": "4/4", "prog": [0, 4, 5, 0],    "key_label": "G major"},
    {"file": "song4.mid",  "root": "D", "octave": 3, "scale": "dorian",      "bpm": 75,  "ts": "6/8", "prog": [0, 3, 0, 4],    "key_label": "D dorian"},
    {"file": "song5.mid",  "root": "E", "octave": 3, "scale": "minor",       "bpm": 110, "ts": "4/4", "prog": [0, 6, 5, 4],    "key_label": "E minor"},
    {"file": "song6.mid",  "root": "F", "octave": 4, "scale": "major",       "bpm": 130, "ts": "4/4", "prog": [0, 5, 3, 4],    "key_label": "F major"},
    {"file": "song7.mid",  "root": "B", "octave": 3, "scale": "minor",       "bpm": 60,  "ts": "3/4", "prog": [0, 3, 4, 0],    "key_label": "B minor"},
    {"file": "song8.mid",  "root": "D", "octave": 4, "scale": "mixolydian",  "bpm": 155, "ts": "4/4", "prog": [0, 4, 0, 3],    "key_label": "D mixolydian"},
    {"file": "song9.mid",  "root": "C", "octave": 3, "scale": "harmonic_min","bpm": 85,  "ts": "4/4", "prog": [0, 5, 6, 4],    "key_label": "C harmonic minor"},
    {"file": "song10.mid", "root": "A", "octave": 4, "scale": "pentatonic",  "bpm": 100, "ts": "4/4", "prog": [0, 2, 3, 0],    "key_label": "A pentatonic"},
]

RHYTHM_POOL = [0.25, 0.5, 0.5, 0.75, 1.0, 1.0, 1.5]


def note_name_to_midi(root_name, octave):
    """Convert e.g. ('C#', 4) -> MIDI pitch number."""
    idx = NOTE_NAMES.index(root_name)
    return 12 * (octave + 1) + idx


def build_scale_pitches(root_midi, scale_name, span=2):
    """Return MIDI pitch numbers spanning `span` octaves of the given scale."""
    intervals = SCALES[scale_name]
    pitches = []
    for o in range(span):
        for iv in intervals:
            pitches.append(root_midi + iv + 12 * o)
    return pitches


def make_melody_part(scale_pitches, bpm, num_notes=64, motif_repeat=4):
    """Generate a melodic line using a short motif repeated/varied across the piece."""
    part = stream.Part()
    part.insert(0, instrument.Piano())

    offset = 0.0
    rng = random.Random(bpm)  # deterministic-per-song seed for reproducibility

    # Build a short motif (4-6 scale-degree steps), then develop it
    motif_len = rng.choice([4, 5, 6])
    motif = [rng.choice(scale_pitches[: len(scale_pitches) // 2]) for _ in range(motif_len)]

    generated = 0
    while generated < num_notes:
        # Alternate between the motif (varied) and freer scale-walk phrases
        if generated % (motif_len * motif_repeat) < motif_len:
            phrase = motif
        else:
            walk_len = rng.choice([4, 5, 6, 8])
            start = rng.choice(scale_pitches)
            phrase = [start]
            for _ in range(walk_len - 1):
                step = rng.choice([-2, -1, 1, 2, 3, -3])
                idx = scale_pitches.index(phrase[-1]) if phrase[-1] in scale_pitches else 0
                new_idx = max(0, min(len(scale_pitches) - 1, idx + step))
                phrase.append(scale_pitches[new_idx])

        for pitch in phrase:
            if generated >= num_notes:
                break
            dur = rng.choice(RHYTHM_POOL)
            # Occasionally stack a third for a simple chord hit
            if rng.random() < 0.15:
                third_idx = scale_pitches.index(pitch) + 2 if pitch in scale_pitches else 0
                third = scale_pitches[min(third_idx, len(scale_pitches) - 1)]
                c = chord.Chord([pitch, third])
                c.duration.quarterLength = dur
                part.insert(offset, c)
            else:
                n = note.Note(pitch)
                n.duration.quarterLength = dur
                part.insert(offset, n)
            offset += dur
            generated += 1

    return part


def make_bass_part(root_midi, prog, scale_name, num_bars=16, beats_per_bar=4):
    """Simple root-motion bass line following the chord progression."""
    part = stream.Part()
    part.insert(0, instrument.ElectricBass())
    intervals = SCALES[scale_name]
    offset = 0.0
    for bar in range(num_bars):
        degree = prog[bar % len(prog)]
        deg_idx = degree % len(intervals)
        octave_shift = 12 * (degree // len(intervals))
        bass_pitch = root_midi - 12 + intervals[deg_idx] + octave_shift
        n = note.Note(bass_pitch)
        n.duration.quarterLength = beats_per_bar
        part.insert(offset, n)
        offset += beats_per_bar
    return part


def build_song(bp):
    """Build one complete music21 Score from a blueprint dict."""
    root_midi = note_name_to_midi(bp["root"], bp["octave"])
    scale_pitches = build_scale_pitches(root_midi, bp["scale"], span=2)

    s = stream.Score()
    s.insert(0, tempo.MetronomeMark(number=bp["bpm"]))
    num, den = bp["ts"].split("/")
    s.insert(0, meter.TimeSignature(bp["ts"]))

    melody = make_melody_part(scale_pitches, bp["bpm"], num_notes=72, motif_repeat=4)
    bass = make_bass_part(root_midi, bp["prog"], bp["scale"], num_bars=18, beats_per_bar=int(num))

    s.append(melody)
    s.append(bass)
    return s


def main():
    print("\n🎵  MelodyVerse AI — Song Generator")
    print("=" * 45)
    os.makedirs(SONGS_DIR, exist_ok=True)

    for bp in BLUEPRINTS:
        out_path = os.path.join(SONGS_DIR, bp["file"])
        print(f"  Building {bp['file']:12s}  "
              f"({bp['key_label']:18s}  {bp['bpm']:3d} BPM  {bp['ts']})")
        try:
            song = build_song(bp)
            song.write("midi", fp=out_path)
        except Exception as exc:
            print(f"    ⚠  Failed to build {bp['file']}: {exc}")

    created = [f for f in os.listdir(SONGS_DIR) if f.endswith(".mid")]
    print(f"\n✅  Created {len(created)} MIDI files in '{SONGS_DIR}/'\n")


if __name__ == "__main__":
    main()
