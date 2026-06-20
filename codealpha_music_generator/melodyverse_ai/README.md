# MelodyVerse AI

An end-to-end AI music generation project: a from-scratch MIDI dataset, a
`music21` preprocessing pipeline, a bidirectional LSTM composer built in
TensorFlow/Keras, and a Flask dashboard to drive every step.

No external dataset downloads are required — the seed songs are generated
procedurally by `create_songs.py`.

## Project structure

```
melodyverse_ai/
├── songs/                  # generated MIDI seed dataset (created at runtime)
├── templates/               # Flask/Jinja2 HTML pages
├── static/
│   ├── css/main.css         # dark neon / glassmorphism theme
│   ├── js/app.js            # waveform animation + status polling
│   ├── images/               # loss/accuracy plots land here after training
│   └── audio/
├── create_songs.py          # Step 1 — generate the 10-song seed dataset
├── extract_notes.py          # Step 2 — parse MIDI into note/chord sequences
├── train_network.py          # Step 3 — train the BiLSTM (CLI version)
├── compose_music.py          # Step 4 — generate a new song from the trained model
├── dashboard.py               # Flask app — runs the whole pipeline from a browser
├── helpers.py                  # shared utility functions for the dashboard
└── requirements.txt
```

## Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the pipeline (command line)

Run these in order from the project root:

```bash
python create_songs.py      # builds songs/song1.mid … song10.mid
python extract_notes.py      # builds notes.pkl, mapping.pkl, training_sequences.pkl
python train_network.py       # trains the model, saves model.h5 + plots
python compose_music.py        # generates generated_song.mid
```

Each script checks for its required input files and prints a clear error if
a previous step hasn't been run yet.

## Running the dashboard

```bash
python dashboard.py
```

Then open **http://127.0.0.1:5000**. The dashboard lets you trigger every
pipeline step from the browser:

- **Dataset** — generate the seed songs and extract notes, with live output.
- **Training Center** — set epochs/batch size with sliders, start training,
  and watch a live progress bar and log console (runs in a background
  thread so the page stays responsive).
- **Generator** — compose a new song from the trained model and download
  the resulting MIDI file.
- **Analytics** — view the loss/accuracy curves from the last training run.
- **Library** — browse and download every MIDI file, seed or generated.

## Model architecture

```
Input (sequence of note indices)
  ↓
Embedding
  ↓
Bidirectional LSTM (256 units, return_sequences=True)
  ↓
Dropout (0.3)
  ↓
Bidirectional LSTM (256 units)
  ↓
Dense (256, ReLU)
  ↓
Dropout (0.3)
  ↓
Dense (softmax over vocabulary)
```

Trained with `sparse_categorical_crossentropy`, Adam optimizer,
`EarlyStopping`, and `ModelCheckpoint` (best weights saved to `model.h5`).

## Notes

- The seed dataset is intentionally simple and synthetic — it exists so the
  full pipeline runs without needing any external MIDI downloads or
  licensing concerns. Swap in your own MIDI files under `songs/` (and
  re-run `extract_notes.py` and `train_network.py`) for richer results.
- Training is CPU-friendly for small epoch counts but will be slow without a
  GPU-enabled TensorFlow build for larger runs.
- The Flask app uses an in-process `dict` + lock for training/generation
  status, which works for a single dev server process. For multi-worker
  production deployments, replace this with a shared store (e.g. Redis).
