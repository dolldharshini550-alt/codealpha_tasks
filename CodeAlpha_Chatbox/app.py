# =============================================================
# PROJECT  : TechOrbit — Technical FAQ Chatbot (Space Theme)
# FILE     : app.py
# DESCRIPTION:
#   Flask web server that powers the TechOrbit FAQ chatbot.
#   Loads technical Q&A from faqs.csv, preprocesses with NLTK,
#   builds a TF-IDF model, and returns best-matching answers
#   via cosine similarity when the frontend sends a question.
# =============================================================

# ── IMPORTS ──────────────────────────────────────────────────
from flask import Flask, request, jsonify, render_template
import pandas as pd        # Load and manage faqs.csv
import re                  # Regular expressions for text cleaning
import sys                 # Exit cleanly on startup errors

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ── Try loading NLTK (better preprocessing) ──────────────────
try:
    import nltk
    nltk.download('punkt',     quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt_tab', quiet=True)
    from nltk.corpus import stopwords
    from nltk.stem import PorterStemmer

    STOP_WORDS = set(stopwords.words('english'))
    stemmer    = PorterStemmer()
    USE_NLTK   = True
    print("✓ NLTK loaded — full NLP pipeline active.")

except Exception:
    # Fallback minimal stop-word list if NLTK is unavailable
    STOP_WORDS = {
        'what','is','the','a','an','are','how','can','i','do','does',
        'for','of','to','in','on','at','and','or','be','it','my','me',
        'will','was','were','has','have','had','about','any','some',
        'this','that','with','from','by','as','if','but','not','your',
        'between','difference','use','used','why','when','which','who'
    }
    USE_NLTK = False
    print("✓ NLTK unavailable — using built-in text cleaner.")


# ── CREATE FLASK APP ─────────────────────────────────────────
app = Flask(__name__)  # Flask uses __name__ to find templates/ and static/


# ── TEXT PREPROCESSING ───────────────────────────────────────
def preprocess(text):
    """
    Cleans and normalises a sentence for NLP comparison.
    Steps: lowercase → remove punctuation → split → remove
    stop words → stem (if NLTK) → rejoin.
    """
    text   = text.lower()
    text   = re.sub(r'[^a-z\s]', '', text)   # keep only letters & spaces
    tokens = text.split()
    tokens = [w for w in tokens if w not in STOP_WORDS]
    if USE_NLTK:
        tokens = [stemmer.stem(w) for w in tokens]
    return ' '.join(tokens)


# ── LOAD FAQs & BUILD TF-IDF MODEL ───────────────────────────
def load_and_build():
    """
    Reads faqs.csv and trains a TF-IDF model on all questions.
    Called ONCE at server startup so every request is fast.
    Returns: (DataFrame, TfidfVectorizer, tfidf_matrix)
    """
    try:
        df = pd.read_csv('faqs.csv').dropna()
        print(f"✓ Loaded {len(df)} FAQs from faqs.csv")
    except FileNotFoundError:
        print("ERROR: faqs.csv not found — place it next to app.py")
        sys.exit(1)

    cleaned_questions = [preprocess(q) for q in df['question']]

    # ngram_range=(1,2) → single words + word pairs for richer matching
    vectorizer   = TfidfVectorizer(ngram_range=(1, 2), analyzer='word', min_df=1)
    tfidf_matrix = vectorizer.fit_transform(cleaned_questions)

    return df, vectorizer, tfidf_matrix


# Build model once at startup
df, vectorizer, tfidf_matrix = load_and_build()


# ── ANSWER FINDER ─────────────────────────────────────────────
def find_best_match(user_question, threshold=0.05):
    """
    Finds the best FAQ answer using cosine similarity.
    Returns a dict with 'answer' and 'score' keys.
    threshold: minimum similarity score (0.0–1.0) to count as a match.
    """
    cleaned = preprocess(user_question)

    if not cleaned.strip():
        return {
            "answer": "Please type a proper technical question — e.g. 'What is Docker?' or 'How does async/await work?'",
            "score": 0
        }

    user_vector = vectorizer.transform([cleaned])                      # vectorise user input
    scores      = cosine_similarity(user_vector, tfidf_matrix)[0]     # compare vs all FAQs
    best_index  = scores.argmax()
    best_score  = float(scores[best_index])

    if best_score < threshold:
        return {
            "answer": (
                "🚀 Hmm, I couldn't find a match for that.\n\n"
                "Try asking about:\n"
                "• Programming languages (Python, JavaScript, TypeScript)\n"
                "• Data structures (arrays, trees, hash tables, linked lists)\n"
                "• Web concepts (REST API, HTTP, Flexbox, async/await)\n"
                "• DevOps tools (Docker, Kubernetes, Git)\n"
                "• Cloud & databases (SQL vs NoSQL, cloud computing)\n"
                "• CS fundamentals (Big O, OOP, recursion, ML)"
            ),
            "score": best_score
        }

    return {
        "answer": df.iloc[best_index]['answer'],
        "score":  round(best_score, 4)
    }


# ── ROUTES ───────────────────────────────────────────────────

@app.route('/')
def index():
    """Serves the chatbot HTML page from templates/index.html."""
    return render_template('index.html')


@app.route('/ask', methods=['POST'])
def ask():
    """
    Receives POST JSON: { "question": "What is Docker?" }
    Returns JSON:      { "answer": "Docker is a containerisation..." }
    """
    data     = request.get_json()
    question = data.get('question', '').strip()

    if not question:
        return jsonify({"answer": "Please type a question first."})

    result = find_best_match(question)
    return jsonify({"answer": result["answer"]})


@app.route('/suggestions', methods=['GET'])
def suggestions():
    """Returns a random sample of 6 FAQ questions for the UI chips."""
    sample = df['question'].sample(n=min(6, len(df))).tolist()
    return jsonify({"suggestions": sample})


# ── START SERVER ─────────────────────────────────────────────
if __name__ == '__main__':
    print()
    print("=" * 55)
    print("   🚀  TechOrbit — Technical FAQ Chatbot")
    print("=" * 55)
    print("   Open in browser → http://127.0.0.1:5000/")
    print("   Press Ctrl+C to stop.")
    print("=" * 55)
    print()
    app.run(debug=True, host='127.0.0.1', port=5000)