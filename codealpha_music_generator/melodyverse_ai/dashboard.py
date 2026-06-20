"""
dashboard.py — MelodyVerse AI
Flask web application — run with:  python dashboard.py
"""

import os
import io
import sys
import json
import time
import pickle
import subprocess
import threading
import traceback

from flask import (
    Flask, render_template, jsonify, request,
    send_file, redirect, url_for, flash
)

import helpers

app = Flask(__name__)
# For local/demo use only. In any real deployment, set the SECRET_KEY
# environment variable instead of relying on this hardcoded fallback.
app.secret_key = os.environ.get("SECRET_KEY", "melodyverse_dev_only_secret")

# ── Global training state (in-process) ────────────────────────────────────────
training_state = {
    "running":   False,
    "progress":  0,
    "epoch":     0,
    "total":     0,
    "loss":      None,
    "accuracy":  None,
    "log":       [],
    "done":      False,
    "error":     None,
}
training_lock = threading.Lock()

# ── Generation state ──────────────────────────────────────────────────────────
gen_state = {
    "running": False,
    "done":    False,
    "error":   None,
    "log":     [],
}
gen_lock = threading.Lock()


# ══════════════════════════════════════════════════════════════════════════════
# PAGES
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/")
def home():
    status = helpers.pipeline_status()
    stats  = helpers.get_dataset_stats()
    return render_template("home.html", status=status, stats=stats)


@app.route("/dataset")
def dataset():
    songs = helpers.get_song_list()
    stats = helpers.get_dataset_stats()
    return render_template("dataset.html", songs=songs, stats=stats)


@app.route("/train")
def train():
    stats = helpers.get_dataset_stats()
    history = helpers.get_training_history()
    return render_template("train.html", stats=stats, history=history)


@app.route("/generate")
def generate():
    status = helpers.pipeline_status()
    return render_template("generate.html", status=status)


@app.route("/analytics")
def analytics():
    history = helpers.get_training_history()
    stats   = helpers.get_dataset_stats()
    return render_template("analytics.html", history=history, stats=stats)


@app.route("/library")
def library():
    songs  = helpers.get_song_list()
    status = helpers.pipeline_status()
    return render_template("library.html", songs=songs, status=status)


@app.route("/contact")
def contact():
    return render_template("contact.html")


# ══════════════════════════════════════════════════════════════════════════════
# API — PIPELINE ACTIONS
# ══════════════════════════════════════════════════════════════════════════════

@app.route("/api/create_songs", methods=["POST"])
def api_create_songs():
    try:
        result = subprocess.run(
            [sys.executable, "create_songs.py"],
            capture_output=True, text=True, timeout=120
        )
        ok = result.returncode == 0
        return jsonify({
            "success": ok,
            "stdout":  result.stdout,
            "stderr":  result.stderr,
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/api/extract_notes", methods=["POST"])
def api_extract_notes():
    try:
        result = subprocess.run(
            [sys.executable, "extract_notes.py"],
            capture_output=True, text=True, timeout=180
        )
        ok = result.returncode == 0
        return jsonify({
            "success": ok,
            "stdout":  result.stdout,
            "stderr":  result.stderr,
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


# ── Training (threaded, with progress) ────────────────────────────────────────

def _train_thread(epochs, batch_size):
    global training_state
    with training_lock:
        training_state.update({
            "running": True, "done": False, "error": None,
            "progress": 0, "epoch": 0, "total": epochs, "log": [],
        })
    try:
        import numpy as np
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
        from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, Callback

        # Load data
        with open("training_sequences.pkl", "rb") as f:
            seq_data = pickle.load(f)
        n_vocab = seq_data["n_vocab"]
        seq_len = seq_data["seq_length"]
        X_raw   = seq_data["X"]
        y_raw   = seq_data["y"]
        X_int   = np.clip(np.round(X_raw * n_vocab).astype(np.int32), 0, n_vocab - 1)

        # Build model
        inp = keras.Input(shape=(seq_len,))
        x   = layers.Embedding(n_vocab, 64)(inp)
        x   = layers.Bidirectional(layers.LSTM(256, return_sequences=True))(x)
        x   = layers.Dropout(0.3)(x)
        x   = layers.Bidirectional(layers.LSTM(256))(x)
        x   = layers.Dense(256, activation="relu")(x)
        x   = layers.Dropout(0.3)(x)
        out = layers.Dense(n_vocab, activation="softmax")(x)
        model = keras.Model(inp, out)
        model.compile(
            loss="sparse_categorical_crossentropy",
            optimizer=keras.optimizers.Adam(0.001),
            metrics=["accuracy"],
        )

        class ProgressCallback(Callback):
            def on_epoch_end(self, epoch, logs=None):
                logs = logs or {}
                with training_lock:
                    training_state["epoch"]    = epoch + 1
                    training_state["progress"] = int((epoch + 1) / epochs * 100)
                    training_state["loss"]     = round(float(logs.get("loss", 0)), 4)
                    training_state["accuracy"] = round(float(logs.get("accuracy", 0)), 4)
                    training_state["log"].append(
                        f"Epoch {epoch+1}/{epochs} — "
                        f"loss: {training_state['loss']}  "
                        f"acc: {training_state['accuracy']}"
                    )

        fit_result = model.fit(
            X_int, y_raw,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=0.1,
            callbacks=[
                EarlyStopping(monitor="loss", patience=5, restore_best_weights=True),
                ModelCheckpoint("model.h5", monitor="loss", save_best_only=True),
                ProgressCallback(),
            ],
            verbose=0,
        )

        # Save history (real per-epoch values from Keras, not the log strings)
        history = {k: [float(v) for v in vals] for k, vals in fit_result.history.items()}
        with open("training_history.pkl", "wb") as f:
            pickle.dump(history, f)

        # Save loss/accuracy plots so the Analytics page has something to show
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        os.makedirs("static/images", exist_ok=True)
        epoch_range = range(1, len(history.get("loss", [])) + 1)

        plt.figure(figsize=(8, 4))
        plt.plot(epoch_range, history["loss"], "c-o", label="Train Loss")
        if "val_loss" in history:
            plt.plot(epoch_range, history["val_loss"], "m--o", label="Val Loss")
        plt.title("Training Loss"); plt.xlabel("Epoch"); plt.ylabel("Loss")
        plt.legend(); plt.tight_layout()
        plt.savefig("static/images/loss_plot.png", dpi=100)
        plt.close()

        plt.figure(figsize=(8, 4))
        plt.plot(epoch_range, history["accuracy"], "c-o", label="Train Accuracy")
        if "val_accuracy" in history:
            plt.plot(epoch_range, history["val_accuracy"], "m--o", label="Val Accuracy")
        plt.title("Training Accuracy"); plt.xlabel("Epoch"); plt.ylabel("Accuracy")
        plt.legend(); plt.tight_layout()
        plt.savefig("static/images/accuracy_plot.png", dpi=100)
        plt.close()

        with training_lock:
            training_state["running"]  = False
            training_state["done"]     = True
            training_state["progress"] = 100

    except Exception as exc:
        with training_lock:
            training_state["running"] = False
            training_state["error"]   = str(exc)
            training_state["log"].append(f"ERROR: {exc}")


@app.route("/api/start_training", methods=["POST"])
def api_start_training():
    data       = request.get_json() or {}
    epochs     = int(data.get("epochs", 50))
    batch_size = int(data.get("batch_size", 64))

    if not os.path.exists("training_sequences.pkl"):
        return jsonify({"success": False, "error": "Run extract_notes.py first"}), 400

    with training_lock:
        if training_state["running"]:
            return jsonify({"success": False, "error": "Training already running"}), 409

    t = threading.Thread(target=_train_thread, args=(epochs, batch_size), daemon=True)
    t.start()
    return jsonify({"success": True, "message": "Training started"})


@app.route("/api/training_status")
def api_training_status():
    with training_lock:
        return jsonify(dict(training_state))


# ── Music generation (threaded) ───────────────────────────────────────────────

def _generate_thread():
    global gen_state
    with gen_lock:
        gen_state.update({"running": True, "done": False, "error": None, "log": []})
    try:
        result = subprocess.run(
            [sys.executable, "compose_music.py"],
            capture_output=True, text=True, timeout=300
        )
        with gen_lock:
            gen_state["running"] = False
            gen_state["done"]    = result.returncode == 0
            if result.returncode != 0:
                gen_state["error"] = result.stderr
            gen_state["log"] = result.stdout.splitlines()
    except Exception as exc:
        with gen_lock:
            gen_state["running"] = False
            gen_state["error"]   = str(exc)


@app.route("/api/start_generation", methods=["POST"])
def api_start_generation():
    if not os.path.exists("model.h5"):
        return jsonify({"success": False, "error": "Model not trained yet"}), 400
    with gen_lock:
        if gen_state["running"]:
            return jsonify({"success": False, "error": "Generation already running"}), 409
    t = threading.Thread(target=_generate_thread, daemon=True)
    t.start()
    return jsonify({"success": True})


@app.route("/api/generation_status")
def api_generation_status():
    with gen_lock:
        return jsonify(dict(gen_state))


# ── Stats / history API ───────────────────────────────────────────────────────

@app.route("/api/stats")
def api_stats():
    return jsonify(helpers.get_dataset_stats())


@app.route("/api/history")
def api_history():
    h = helpers.get_training_history()
    return jsonify(h or {})


@app.route("/api/status")
def api_status():
    return jsonify(helpers.pipeline_status())


# ── File downloads ────────────────────────────────────────────────────────────

@app.route("/download/generated")
def download_generated():
    path = "generated_song.mid"
    if not os.path.exists(path):
        flash("No generated song found. Run the generator first.", "error")
        return redirect(url_for("generate"))
    return send_file(path, as_attachment=True, download_name="melodyverse_generated.mid")


@app.route("/download/song/<filename>")
def download_song(filename):
    from werkzeug.utils import secure_filename
    safe_name = secure_filename(filename)
    songs_dir = os.path.abspath("songs")
    path = os.path.abspath(os.path.join(songs_dir, safe_name))
    # Guard against path traversal: resolved path must stay inside songs/
    if not path.startswith(songs_dir + os.sep) or not os.path.exists(path):
        return jsonify({"error": "File not found"}), 404
    return send_file(path, as_attachment=True)


# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    os.makedirs("static/images", exist_ok=True)
    os.makedirs("static/audio",  exist_ok=True)
    print("\n🚀  MelodyVerse AI  —  http://127.0.0.1:5001\n")
    app.run(debug=True, host="0.0.0.0", port=5001)