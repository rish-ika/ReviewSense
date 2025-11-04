from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from enhanced_model import EnhancedReviewDetector
from amazon_scraper import AmazonReviewScraper
from flipkart_scraper import scrape_reviews as flipkart_scrape_reviews
import secrets
import json
import os
import uuid
import time
import traceback
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__, template_folder='templates')
app.secret_key = secrets.token_hex(16)

# Directory for storing temporary review data
TEMP_DIR = 'temp_reviews'
if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

# Initialize the model once
try:
    detector = EnhancedReviewDetector()
    print("Model initialized successfully")
except Exception as e:
    print(f"Error initializing model: {e}")
    detector = None

# User storage
USERS_FILE = 'users.json'

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f)

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        users = load_users()
        
        if username in users:
            return render_template('register.html', error="Username already exists")
        
        if password != confirm_password:
            return render_template('register.html', error="Passwords do not match")
        
        if len(password) < 4:
            return render_template('register.html', error="Password must be at least 4 characters long")
        
        users[username] = generate_password_hash(password)
        save_users(users)
        
        return render_template('register.html', success="Registration successful! You can now login.")
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        users = load_users()
        
        if username not in users:
            return render_template('login.html', error="User not found")
        
        if check_password_hash(users[username], password):
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('scrape'))
        
        return render_template('login.html', error="Invalid password")
    
    return render_template('login.html')

@app.route('/scrape', methods=['GET', 'POST'])
def scrape():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        url = request.form.get('url')
        manual_reviews = request.form.get('manual_reviews')
        action = request.form.get('action')
        reviews = []
        
        try:
            if action == 'manual' and manual_reviews:
                # Process manually entered reviews
                manual_review_list = [
                    {'text': review.strip(), 'title': f'Manual Review #{i+1}'}
                    for i, review in enumerate(manual_reviews.split('\n')) 
                    if review.strip()
                ]
                reviews = manual_review_list
            
            elif url and action == 'scrape':
                if 'amazon' in url.lower():
                    scraper = AmazonReviewScraper()
                    reviews = scraper.scrape_reviews(url)
                elif 'flipkart' in url.lower():
                    raw_reviews = flipkart_scrape_reviews(url)
                    reviews = [{'text': review, 'title': f'Review #{i+1}'} for i, review in enumerate(raw_reviews) if review.strip()]
            
            if not reviews:
                return render_template('scrape.html', error="No valid reviews found.")
            
            reviews_file = os.path.join(TEMP_DIR, f"reviews_{uuid.uuid4().hex}.json")
            with open(reviews_file, 'w', encoding='utf-8') as f:
                json.dump(reviews, f, ensure_ascii=False, indent=2)
            
            session['reviews_file'] = reviews_file
            return redirect(url_for('reviews'))
        
        except Exception as e:
            traceback.print_exc()
            return render_template('scrape.html', error=f"Error processing reviews: {e}")
    
    return render_template('scrape.html')

@app.route('/reviews')
def reviews():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    reviews_file = session.get('reviews_file')
    if not reviews_file or not os.path.exists(reviews_file):
        return redirect(url_for('scrape'))
    
    with open(reviews_file, 'r', encoding='utf-8') as f:
        reviews = json.load(f)
    
    return render_template('reviews.html', reviews=reviews)

@app.route('/analyze/<int:review_index>')
def analyze_review(review_index):
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    reviews_file = session.get('reviews_file')
    if not reviews_file or not os.path.exists(reviews_file):
        flash("No reviews found. Try scraping again.")
        return redirect(url_for('scrape'))
    
    with open(reviews_file, 'r', encoding='utf-8') as f:
        reviews = json.load(f)
    
    if not reviews or review_index >= len(reviews):
        flash("Invalid review index. Try scraping again.")
        return redirect(url_for('scrape'))
    
    review = reviews[review_index]
    if detector is None:
        return render_template('error.html', message="Model not initialized.")
    
    result = detector.predict(review['text'])
    session['analysis_result'] = result
    session['review_text'] = review['text']
    
    return redirect(url_for('result'))

@app.route('/result')
def result():
    if 'logged_in' not in session:
        return redirect(url_for('login'))
    
    result = session.get('analysis_result')
    review_text = session.get('review_text')
    
    if not result:
        flash("No analysis result found. Try analyzing again.")
        return redirect(url_for('reviews'))
    
    return render_template('result.html', result=result, review=review_text)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
