# enhanced_model.py
import numpy as np
import spacy
import pandas as pd
import os
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
import warnings
import subprocess
from textblob import TextBlob
import re

warnings.filterwarnings('ignore')

class EnhancedReviewDetector:
    def __init__(self, model_dir='models', csv_path=None):
        self._ensure_spacy_model()
        self.nlp = spacy.load('en_core_web_sm')

        self.model_dir = model_dir
        os.makedirs(model_dir, exist_ok=True)
        self.model_path = os.path.join(model_dir, 'review_detector_model.pkl')
        self.vectorizer_path = os.path.join(model_dir, 'review_vectorizer.pkl')
        self.csv_path = csv_path or os.path.join('static', 'exdata.csv')

        self.vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 3), min_df=2)
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)

        if self.load_model():
            print("Existing model loaded successfully.")
        else:
            print("No existing model found. Training a new model...")
            self._train_and_save_model()

    def load_model(self):
        """Load existing trained model and vectorizer if they exist."""
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.vectorizer_path):
                self.model = joblib.load(self.model_path)
                self.vectorizer = joblib.load(self.vectorizer_path)
                print("Existing model and vectorizer loaded successfully.")

                # Ensure the vectorizer does not change the feature size
                self.vectorizer.max_features = 10000
                return True
        except Exception as e:
            print(f"Error loading model: {e}")
        return False

    def _ensure_spacy_model(self):
        try:
            spacy.load('en_core_web_sm')
        except IOError:
            print("Downloading SpaCy model...")
            subprocess.run(['python', '-m', 'spacy', 'download', 'en_core_web_sm'], check=True)

    def _train_and_save_model(self):
        print("Training model...")
        if os.path.exists(self.csv_path):
            result = self.train_from_csv(self.csv_path)
            if result.get('success'):
                print("Model trained successfully from CSV")
                return
        print("Falling back to sample data training...")
        sample_reviews = [
            "This product is amazing! I love everything about it!",
            "Worst product ever! Don't buy it!!!",
            "Great quality and value for money",
            "Terrible experience, would not recommend"
        ]
        sample_labels = [1, 0, 1, 0]  # 1 for genuine, 0 for fake
        self._train_model(sample_reviews, sample_labels)

    def _train_model(self, reviews, labels):
        if not reviews or not labels:
            print("Error: No data provided for training.")
            return
        X_text = self.vectorizer.fit_transform(reviews).toarray()
        X_linguistic = np.array([self.extract_linguistic_features(review) for review in reviews])
        X_sentiment_values = [self.analyze_sentiment(review)[0] for review in reviews]
        X_sentiment = np.array(X_sentiment_values)

        if X_linguistic.shape[0] != X_text.shape[0] or X_sentiment.shape[0] != X_text.shape[0]:
            print(f"Shape mismatch: X_text={X_text.shape}, X_linguistic={X_linguistic.shape}, X_sentiment={X_sentiment.shape}")
            return


        X_combined = np.hstack([X_text, X_linguistic, X_sentiment])
        self.model.fit(X_combined, labels)
        joblib.dump(self.vectorizer, self.vectorizer_path)
        self._save_model()

    def train_from_csv(self, csv_path):
        """Train the model using a CSV file containing reviews and labels."""
        try:
            df = pd.read_csv(csv_path, encoding='cp1252')

            if 'review' not in df.columns or 'label' not in df.columns:
                raise ValueError("CSV must contain 'review' and 'label' columns")

            df = df.dropna(subset=['review', 'label'])
            df['label'] = df['label'].astype(int)

            valid_labels = {0, 1}
            if not set(df['label'].unique()).issubset(valid_labels):
                raise ValueError("Labels must be either 0 (fake) or 1 (genuine)")

            reviews = df['review'].astype(str).tolist()
            labels = df['label'].tolist()

            self._train_model(reviews, labels)

            return {'success': True, 'total_reviews': len(reviews), 'genuine_reviews': labels.count(1), 'fake_reviews': labels.count(0)}
        except Exception as e:
            print(f"Training from CSV failed: {e}")
            return {'success': False, 'error': str(e)}

    def _save_model(self):
        """Save the trained model and vectorizer."""
        try:
            joblib.dump(self.model, self.model_path)
            print(f"Model saved to {self.model_path}")
            return True
        except Exception as e:
            print(f"Error saving model: {e}")
            return False

    def extract_linguistic_features(self, text):
        doc = self.nlp(text)
        num_sentences = len(list(doc.sents))
        avg_word_length = np.mean([len(token.text) for token in doc if not token.is_punct])
        num_exclamations = text.count('!')
        num_questions = text.count('?')
        num_tokens = len(doc)
        adj_ratio = len([token for token in doc if token.pos_ == 'ADJ']) / num_tokens if num_tokens > 0 else 0
        adv_ratio = len([token for token in doc if token.pos_ == 'ADV']) / num_tokens if num_tokens > 0 else 0
        caps_ratio = sum(1 for c in text if c.isupper()) / len(text) if len(text) > 0 else 0
        punct_ratio = len([token for token in doc if token.is_punct]) / num_tokens if num_tokens > 0 else 0
        return np.array([
            num_sentences, avg_word_length, num_exclamations, num_questions,
            adj_ratio, adv_ratio, caps_ratio, punct_ratio
        ])

    def analyze_sentiment(self, text):
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        intensity = abs(polarity)

         # Classify sentiment
        if polarity > 0.1:
            sentiment_class = "Positive"
        elif polarity < -0.1:
            sentiment_class = "Negative"
        else:
            sentiment_class = "Neutral"

        emotional_words = ['love', 'hate', 'atleast', 'amazing', 'terrible', 'excellent',
                           'awful', 'great', 'bad', 'worst', 'best', 'horrible']
        words = re.findall(r'\b\w+\b', text.lower())
        emotional_count = sum(1 for word in words if word in emotional_words)
        emotional_ratio = emotional_count / max(1, len(words))
        return np.array([polarity, subjectivity, intensity, emotional_ratio]), sentiment_class

    def predict(self, review):
        doc = self.nlp(review)
    
    # Extract features
        X_text = self.vectorizer.transform([review]).toarray()
        X_linguistic = self.extract_linguistic_features(review).reshape(1, -1)
    
    # Extract sentiment values **only once**
        sentiment_values, sentiment_class = self.analyze_sentiment(review)
        X_sentiment = np.array(sentiment_values).reshape(1, -1)  # ✅ Properly converted before reshaping

    # Combine all features
        X_combined = np.hstack([X_text, X_linguistic, X_sentiment])

    # Make prediction
        prediction = self.model.predict(X_combined)[0]
        probability = self.model.predict_proba(X_combined)[0]

    # Prepare detailed feature analysis
        pos_counts = {
        'nouns': len([token for token in doc if token.pos_ == 'NOUN']),
        'verbs': len([token for token in doc if token.pos_ == 'VERB']),
        'adjectives': len([token for token in doc if token.pos_ == 'ADJ']),
        'adverbs': len([token for token in doc if token.pos_ == 'ADV'])
        }

        total_tokens = len(doc) if len(doc) > 0 else 1  # Avoid division by zero

        features = {
        'text_stats': {
            'length': len(review),
            'word_count': len(review.split()),
            'unique_words': len(set(review.split())),
            'avg_word_length': sum(len(word) for word in review.split()) / len(review.split()) if review.split() else 0,
            'num_sentences': len(list(doc.sents))
        },
        'style_markers': {
            'exclamations': review.count('!'),
            'question_marks': review.count('?'),
            'capitals': sum(1 for c in review if c.isupper()),  # Total capital letters
            'uppercase_words': sum(1 for word in review.split() if word.isupper() and len(word) > 1),  # Full uppercase words
            'superlative_words': sum(review.lower().count(word) for word in ['best', 'worst', 'greatest', 'amazing', 'excellent', 'fantastic', 'incredible', 'superb']),
            'capitals_ratio': sum(1 for c in review if c.isupper()) / len(review) if len(review) > 0 else 0
        },
        'linguistic_analysis': {
            'adj_ratio': pos_counts['adjectives'] / total_tokens,
            'adv_ratio': pos_counts['adverbs'] / total_tokens,
            'noun_ratio': pos_counts['nouns'] / total_tokens,
            'verb_ratio': pos_counts['verbs'] / total_tokens,
            'complexity_score': (len(list(doc.sents)) / max(1, total_tokens)) * (1 + pos_counts['adjectives'] / max(1, total_tokens) + pos_counts['adverbs'] / max(1, total_tokens))
        },
        'sentiment': {
            'emotional_ratio': float(sentiment_values[3]),
            'subjectivity': float(sentiment_values[1]),
            'score': float(sentiment_values[0]),
            'intensity': float(sentiment_values[2]),
            'sentiment_class': sentiment_class
        }
    }

        return {
        'prediction': 'Genuine' if prediction == 1 else 'Fake',
        'confidence': float(max(probability)),
        'features': features  # Ensure 'features' is included in the response
    }


