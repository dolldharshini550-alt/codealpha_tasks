# =============================================================
# PROJECT  : TechOrbit — Terminal FAQ Chatbot
# FILE     : faq-chatbox.py
# DESCRIPTION:
#   A standalone command-line version of the TechOrbit chatbot.
#   Run this directly to interact with the FAQ engine in the
#   terminal without needing Flask or a browser.
#   Uses the same NLP pipeline as app.py.
# =============================================================

# ── IMPORTS ──────────────────────────────────────────────────
import pandas as pd      # Reads and manages faqs.csv
import re                # Text cleaning with regex
import sys               # Clean exit on errors

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ── NLTK SETUP ───────────────────────────────────────────────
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
    STOP_WORDS = {
        'what','is','the','a','an','are','how','can','i','do','does',
        'for','of','to','in','on','at','and','or','be','it','my','me',
        'will','was','were','has','have','had','about','any','some',
        'this','that','with','from','by','as','if','but','not','your',
        'between','difference','use','used','why','when','which','who'
    }
    USE_NLTK = False
    print("✓ Running without NLTK — using built-in cleaner.")


# ── TEXT PREPROCESSING ───────────────────────────────────────
def preprocess(text):
    """
    Cleans a sentence for NLP comparison.
    Steps: lowercase → strip punctuation → remove stop words → stem.

    Example (with NLTK):
      Input:  "What is the difference between Docker and Kubernetes?"
      Output: "differ docker kubernet"
    """
    text   = text.lower()
    text   = re.sub(r'[^a-z\s]', '', text)
    tokens = text.split()
    tokens = [w for w in tokens if w not in STOP_WORDS]
    if USE_NLTK:
        tokens = [stemmer.stem(w) for w in tokens]
    return ' '.join(tokens)


# ── LOAD FAQs ────────────────────────────────────────────────
def load_faqs(filepath='faqs.csv'):
    """
    Reads faqs.csv and returns a clean DataFrame.
    The CSV must have 'question' and 'answer' columns.
    """
    try:
        df = pd.read_csv(filepath)
        for col in ['question', 'answer']:
            if col not in df.columns:
                print(f"ERROR: Column '{col}' missing in faqs.csv")
                sys.exit(1)
        df = df.dropna()
        print(f"✓ Loaded {len(df)} FAQs from {filepath}")
        return df
    except FileNotFoundError:
        print(f"ERROR: '{filepath}' not found. Place it next to this script.")
        sys.exit(1)


# ── BUILD TF-IDF MODEL ───────────────────────────────────────
def build_tfidf_model(questions):
    """
    Converts preprocessed FAQ questions into TF-IDF number vectors.
    ngram_range=(1,2) includes word pairs for better contextual matching.

    Returns: (vectorizer, tfidf_matrix)
    """
    vectorizer   = TfidfVectorizer(ngram_range=(1, 2), analyzer='word', min_df=1)
    tfidf_matrix = vectorizer.fit_transform(questions)
    return vectorizer, tfidf_matrix


# ── FIND BEST MATCH ──────────────────────────────────────────
def find_best_match(user_question, vectorizer, tfidf_matrix, df, threshold=0.05):
    """
    Finds the FAQ answer most similar to the user's question.

    Process:
      1. Preprocess user input using the same pipeline as FAQ questions
      2. Transform it to a TF-IDF vector (using the same vocabulary)
      3. Compute cosine similarity vs all FAQ vectors
      4. Return the answer with the highest score (if above threshold)
    """
    cleaned = preprocess(user_question)

    if not cleaned.strip():
        return "Please type a proper technical question."

    # Use transform() (not fit_transform) — reuse the trained vocabulary
    user_vector       = vectorizer.transform([cleaned])
    similarity_scores = cosine_similarity(user_vector, tfidf_matrix)[0]
    best_index        = similarity_scores.argmax()
    best_score        = similarity_scores[best_index]

    if best_score < threshold:
        return (
            "🚀 Couldn't find a match. Try asking about:\n"
            "  • Python vs JavaScript\n"
            "  • REST APIs or HTTP/HTTPS\n"
            "  • Docker, Kubernetes, DevOps\n"
            "  • SQL vs NoSQL databases\n"
            "  • Machine learning or neural networks\n"
            "  • Big O notation, recursion, OOP\n"
            "  • Git, async/await, TypeScript, Flexbox"
        )

    return df.iloc[best_index]['answer']


# ── WELCOME BANNER ───────────────────────────────────────────
def show_banner():
    """Prints a styled welcome banner in the terminal."""
    print()
    print("╔" + "═" * 58 + "╗")
    print("║        🚀  TECHORBIT — TECHNICAL FAQ CHATBOT          ║")
    print("╠" + "═" * 58 + "╣")
    print("║  Ask me anything about software engineering!          ║")
    print("║                                                        ║")
    print("║  Topics I know:                                       ║")
    print("║  ✦ Languages  — Python, JavaScript, TypeScript        ║")
    print("║  ✦ Concepts   — OOP, recursion, async/await           ║")
    print("║  ✦ Data       — SQL vs NoSQL, hash tables, BST        ║")
    print("║  ✦ DevOps     — Git, Docker, Kubernetes               ║")
    print("║  ✦ Web        — REST API, HTTP/HTTPS, Flexbox         ║")
    print("║  ✦ AI / ML    — Machine learning, neural networks     ║")
    print("║  ✦ Cloud      — Cloud computing, Big O notation       ║")
    print("║                                                        ║")
    print("║  💡 Type 'exit' or 'quit' to stop.                    ║")
    print("╚" + "═" * 58 + "╝")
    print()


# ── MAIN CHATBOT LOOP ────────────────────────────────────────
def run_chatbot():
    """
    Entry point. Loads FAQs, builds the model, then runs
    an interactive question-answer loop in the terminal.
    """
    show_banner()

    df = load_faqs('faqs.csv')

    print("⚙  Processing FAQ questions...")
    preprocessed_questions = [preprocess(q) for q in df['question']]

    vectorizer, tfidf_matrix = build_tfidf_model(preprocessed_questions)

    print("✅ TechOrbit chatbot is ready! Ask your first question.\n")
    print("─" * 60)

    while True:
        try:
            print()
            user_input = input("Ask me a technical question (type 'exit' to quit):\n>> ").strip()
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye, explorer! Keep coding! 🚀\n")
            break

        # ── Exit commands ────────────────────────────────────
        if user_input.lower() in ['exit', 'quit', 'bye', 'q', 'goodbye']:
            print("\n👋 Goodbye, explorer! Keep building great things! 🚀\n")
            break

        # ── Empty input ──────────────────────────────────────
        if not user_input:
            print("⚠  Please type a question first.")
            continue

        # ── Find and display answer ──────────────────────────
        answer = find_best_match(user_input, vectorizer, tfidf_matrix, df)

        print()
        print("┌" + "─" * 58 + "┐")
        print("│  🤖 TechOrbit Answer:                                   │")
        print("├" + "─" * 58 + "┤")
        # Wrap long answers at 56 chars
        words, line = answer.split(), ""
        for word in words:
            if len(line) + len(word) + 1 > 56:
                print(f"│  {line:<56}  │")
                line = word
            else:
                line = (line + " " + word).strip()
        if line:
            print(f"│  {line:<56}  │")
        print("└" + "─" * 58 + "┘")


# ── ENTRY POINT ──────────────────────────────────────────────
if __name__ == "__main__":
    run_chatbot()