"""
train_network.py — MelodyVerse AI
Builds and trains a Bidirectional LSTM model on the extracted note sequences.
Architecture: Embedding → BiLSTM → Dropout → BiLSTM → Dense → Softmax
Saves: model.h5, training_history.pkl
"""

import os
import pickle
import numpy as np
import matplotlib
matplotlib.use("Agg")          # headless backend — no display needed
import matplotlib.pyplot as plt

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint

HISTORY_FILE = "training_history.pkl"
MODEL_FILE   = "model.h5"
SEQ_FILE     = "training_sequences.pkl"
MAPPING_FILE = "mapping.pkl"


# ── Load data ─────────────────────────────────────────────────────────────────

def load_data():
    if not os.path.exists(SEQ_FILE):
        raise FileNotFoundError(
            f"'{SEQ_FILE}' not found. Run  python extract_notes.py  first."
        )
    with open(SEQ_FILE, "rb") as f:
        seq_data = pickle.load(f)
    with open(MAPPING_FILE, "rb") as f:
        mapping = pickle.load(f)
    return seq_data, mapping


# ── Build model ───────────────────────────────────────────────────────────────

def build_model(seq_length, n_vocab, embed_dim=64):
    """
    Bidirectional LSTM model.
    Input shape: (batch, seq_length) — integer indices (not one-hot)
    """
    inp = keras.Input(shape=(seq_length,), name="note_sequence")

    x = layers.Embedding(
        input_dim=n_vocab,
        output_dim=embed_dim,
        name="embedding"
    )(inp)

    x = layers.Bidirectional(
        layers.LSTM(256, return_sequences=True),
        name="bilstm_1"
    )(x)

    x = layers.Dropout(0.3, name="dropout_1")(x)

    x = layers.Bidirectional(
        layers.LSTM(256),
        name="bilstm_2"
    )(x)

    x = layers.Dense(256, activation="relu", name="dense_1")(x)
    x = layers.Dropout(0.3, name="dropout_2")(x)

    out = layers.Dense(n_vocab, activation="softmax", name="softmax_out")(x)

    model = keras.Model(inp, out, name="MelodyVerse_BiLSTM")
    model.compile(
        loss="sparse_categorical_crossentropy",
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        metrics=["accuracy"],
    )
    return model


# ── Plot history ──────────────────────────────────────────────────────────────

def save_plots(history):
    os.makedirs("static/images", exist_ok=True)

    epochs = range(1, len(history["loss"]) + 1)

    # Loss
    plt.figure(figsize=(8, 4))
    plt.plot(epochs, history["loss"], "c-o", label="Train Loss")
    if "val_loss" in history:
        plt.plot(epochs, history["val_loss"], "m--o", label="Val Loss")
    plt.title("Training Loss", fontsize=14)
    plt.xlabel("Epoch"); plt.ylabel("Loss")
    plt.legend(); plt.tight_layout()
    plt.savefig("static/images/loss_plot.png", dpi=100)
    plt.close()

    # Accuracy
    plt.figure(figsize=(8, 4))
    plt.plot(epochs, history["accuracy"], "c-o", label="Train Accuracy")
    if "val_accuracy" in history:
        plt.plot(epochs, history["val_accuracy"], "m--o", label="Val Accuracy")
    plt.title("Training Accuracy", fontsize=14)
    plt.xlabel("Epoch"); plt.ylabel("Accuracy")
    plt.legend(); plt.tight_layout()
    plt.savefig("static/images/accuracy_plot.png", dpi=100)
    plt.close()

    print("  → Plots saved to static/images/")


# ── Main ──────────────────────────────────────────────────────────────────────

def main(epochs=50, batch_size=64):
    print("\n🧠  MelodyVerse AI — Model Trainer")
    print("=" * 45)

    # ── Load data
    print("\n[1/4] Loading data …")
    seq_data, mapping = load_data()
    X        = seq_data["X"]
    y_raw    = seq_data["y"]
    seq_len  = seq_data["seq_length"]
    n_vocab  = seq_data["n_vocab"]
    print(f"  Patterns : {seq_data['n_patterns']}")
    print(f"  Vocab    : {n_vocab}")
    print(f"  Seq len  : {seq_len}")

    # Convert normalised float back to integer indices for Embedding layer
    X_int = np.round(X * n_vocab).astype(np.int32)
    X_int = np.clip(X_int, 0, n_vocab - 1)

    # ── Build model
    print("\n[2/4] Building model …")
    model = build_model(seq_len, n_vocab)
    model.summary()

    # ── Callbacks
    callbacks = [
        EarlyStopping(
            monitor="loss", patience=5, restore_best_weights=True, verbose=1
        ),
        ModelCheckpoint(
            MODEL_FILE, monitor="loss", save_best_only=True, verbose=1
        ),
    ]

    # ── Train
    print(f"\n[3/4] Training  (epochs={epochs}, batch={batch_size}) …")
    hist = model.fit(
        X_int, y_raw,
        epochs=epochs,
        batch_size=batch_size,
        validation_split=0.1,
        callbacks=callbacks,
        verbose=1,
    )

    # ── Save history
    print("\n[4/4] Saving artefacts …")
    history = {k: [float(v) for v in vals] for k, vals in hist.history.items()}
    with open(HISTORY_FILE, "wb") as f:
        pickle.dump(history, f)
    print(f"  → Saved {HISTORY_FILE}")

    save_plots(history)

    print(f"\n✅  Training complete!  Model saved to {MODEL_FILE}\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs",     type=int, default=50)
    parser.add_argument("--batch_size", type=int, default=64)
    args = parser.parse_args()
    main(epochs=args.epochs, batch_size=args.batch_size)