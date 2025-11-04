# 🧠 ReviewSense

## 📘 Overview
**ReviewSense** is an AI-based web application that analyzes and verifies the authenticity of product reviews from popular e-commerce platforms such as **Amazon** and **Flipkart**.  
The system uses **machine learning** and **natural language processing (NLP)** to detect whether a review is **genuine** or **fake**, helping users make more informed purchasing decisions.

---

## ⚙️ Technologies Used
- **Python**
- **Flask** (Web Framework)
- **HTML, CSS** (Frontend)
- **Pandas, NumPy**
- **Scikit-learn**
- **BeautifulSoup / Selenium** (Web Scraping)
- **Machine Learning Algorithms**

---

## 📂 Folder Structure
ReviewSense/
│
├── app/                 # Flask backend application
├── templates/           # HTML templates for the frontend
├── static/              # Images and data (sample1.jpg, sample2.jpg, xdata.csv)
├── models/              # Trained machine learning models
├── amazon_scraper.py    # Amazon review scraper
├── flipkart_scraper.py  # Flipkart review scraper
├── enhanced_model.py    # Enhanced ML model script
├── requirements.txt     # Required Python libraries
└── README.md            # Project documentation

---

## 🧩 Features
✅ Scrapes real product reviews from Amazon and Flipkart  
✅ Uses NLP and ML to detect fake reviews  
✅ User-friendly Flask web interface  
✅ Displays review authenticity percentage  
✅ Lightweight, fast, and easy to deploy  

---

## 🚀 How to Run Locally
Follow these steps to run the project on your system:

1. **Clone the repository**
   ```bash
   git clone https://github.com/<your-username>/ReviewSense.git
   cd ReviewSense
   Install dependencies

2. **Install Dependencies**

   pip install -r requirements.txt

3. **Run the Flask app**

    python app.py

4. **Open in your browser**

    http://127.0.0.1:5000/

📊 Dataset

The dataset contains text reviews scraped from e-commerce platforms and their corresponding labels (genuine/fake).
You can modify or expand the dataset in the static/xdata.csv file to improve model accuracy.

🧠 Machine Learning Model

The model is built using:

TF-IDF Vectorizer for text feature extraction

Logistic Regression / Random Forest classifiers

Tuned hyperparameters for improved accuracy and precision

🔮 Future Improvements

Integration with more e-commerce platforms

Deploying using Streamlit or Flask on cloud

Adding real-time review verification

Improved visualization of results

👩‍💻 Author

**Rishika Ashokan**

📧 rishikashokan@gmail.com
