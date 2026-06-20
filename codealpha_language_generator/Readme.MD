# 🌌 NovaTranslate – Language Translator

> **55 Languages · 1000+ Characters · Speak Every Galaxy**

A space-themed, browser-based translation app built with Python Flask and powered by the free **MyMemory API** — no API key, no signup required.

---

## 📁 Project Structure

```
translater/
├── app.py              # Flask backend – serves the HTML page
├── README.md           # Project documentation
├── static/
│   ├── style.css       # Space theme, animations, responsive grid
│   └── script.js       # Language data, API logic, all interactivity
└── templates/
    └── index.html      # App markup, layout, SVG space objects
```

---

## ✨ Features

| Feature | Details |
|---|---|
| **55 Languages** | Covers South Asian, European, Asian, African, and Middle Eastern languages |
| **1000-char input** | Long texts are auto-chunked into segments for the API |
| **Language search** | Real-time filter bar updates both dropdowns simultaneously |
| **Typewriter output** | Translated text animates in character by character |
| **Swap languages** | Swaps source/target and moves the last translation back to input |
| **Text-to-Speech** | Speaks source or translated text using the Web Speech API |
| **Copy to clipboard** | One-click copy with visual feedback |
| **Download as .txt** | Saves a formatted text file with both source and translation |
| **Star field canvas** | Animated, drifting star field rendered via requestAnimationFrame |
| **Space decorations** | Floating planets, drifting rocket, floating astronaut |
| **Responsive layout** | 3-column grid on desktop collapses to single column on mobile |

---

## 🚀 Getting Started

### Requirements

- Python 3.x
- Flask

### Installation

**Step 1: Install Flask**
```bash
pip install flask
```

**Step 2: Go to the project folder**
```bash
cd translater
```

**Step 3: Run the app**
```bash
python app.py
```

**Step 4: Open in browser**
```
http://127.0.0.1:5002
```

---

## 🌍 Language Coverage

**South Asian:** English, Tamil, Hindi, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Bengali, Urdu, Sinhala, Nepali

**European:** French, Spanish, German, Italian, Portuguese, Dutch, Polish, Russian, Ukrainian, Czech, Slovak, Romanian, Hungarian, Swedish, Danish, Finnish, Norwegian, Greek

**Middle East:** Turkish, Arabic, Hebrew, Persian (Farsi)

**East / Southeast Asia:** Chinese (Simplified), Chinese (Traditional), Japanese, Korean, Vietnamese, Thai, Indonesian, Malay, Filipino, Khmer, Burmese

**Africa:** Swahili, Yoruba, Igbo, Hausa, Amharic, Afrikaans

**Balkans:** Albanian, Bosnian, Croatian

---

## 🔧 How It Works

Translation is handled by the **MyMemory REST API**:

```
GET https://api.mymemory.translated.net/get?q={text}&langpair={source}|{target}
```

Texts up to 1000 chars are split into chunks and fetched in sequence. Results are joined and displayed with a typewriter animation.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Markup | HTML5 (semantic, accessible) |
| Styling | CSS3 – custom properties, Grid, Flexbox, keyframe animations |
| Logic | Vanilla JavaScript (ES2017+, async/await) |
| Fonts | Google Fonts – Orbitron, Inter |
| Translation | MyMemory REST API |
| Speech | Web Speech API (browser built-in) |

---

## ⚠️ Known Limitations

- **MyMemory free tier**: ~1000 translations/day per IP
- **Speech support varies**: depends on OS and browser
- **No offline support**: requires internet connection

---

## 📄 License

Free to use and modify. Translation data © MyMemory — [mymemory.translated.net](https://mymemory.translated.net)