from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import pandas as pd
import logging
import time
import json
import re
from random import randint
import requests
import random

class AmazonReviewScraper:
    def __init__(self):
        self.logger = self._setup_logging()
        self.driver = self._setup_driver()  # ✅ Correctly initializing WebDriver
        
    def _setup_logging(self):
        """Set up logging configuration"""
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        
        fh = logging.FileHandler('amazon_scraper.log')
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        
        ch = logging.StreamHandler()
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
        return logger

    def get_free_proxies(self):
        """Fetch free proxies from a public API"""
        url = "https://hide.mn/en/proxy-list"
        response = requests.get(url)
        
        # Extract proxies (modify parsing if needed)
        proxies = response.text.split("\n")
        return [proxy.strip() for proxy in proxies if proxy.strip()]

    def _setup_driver(self):
        """Setup Chrome WebDriver with a random free proxy"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920x1080')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')

        # Get free proxies
        proxy_list = self.get_free_proxies()
        if proxy_list:
            proxy = random.choice(proxy_list)
            chrome_options.add_argument(f'--proxy-server=http://{proxy}')
            print(f"Using proxy: {proxy}")

        # ✅ Correct Placement of User-Agent & Headers
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/90.0.4430.212 Safari/537.36',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1'
        ]
        chrome_options.add_argument(f'user-agent={random.choice(user_agents)}')
        
        # Add additional headers to mimic a real browser
        chrome_options.add_argument('--accept-language=en-US,en;q=0.9')
        chrome_options.add_argument('--referer=https://www.google.com/')

        return webdriver.Chrome(options=chrome_options)  # ✅ Correct return placement
    
    def extract_asin(self, url):
        """Extract ASIN from Amazon URL"""
        asin_patterns = [
            r'/dp/([A-Z0-9]{10})',
            r'/product/([A-Z0-9]{10})',
            r'/gp/product/([A-Z0-9]{10})',
            r'B[A-Z0-9]{9}',
        ]
        
        for pattern in asin_patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None


    def scrape_reviews(self, product_identifier, pages=1):
        """Scrape reviews using Selenium"""
        try:
            asin = self.extract_asin(product_identifier)
            if not asin:
                self.logger.error("Could not extract ASIN from URL")
                return []
                
            self.logger.info(f"Using ASIN: {asin}")
            reviews = []
            
            # Try different URL patterns
            url_patterns = [
                f"https://www.amazon.in/product-reviews/{asin}",
                f"https://www.amazon.in/dp/{asin}/ref=cm_cr_arp_d_product_top?ie=UTF8",
                f"https://www.amazon.in/gp/customer-reviews/widgets/average-customer-review/popover/ref=dpx_acr_pop_?contextId=dpx&asin={asin}"
            ]
            
            for base_url in url_patterns:
                self.logger.info(f"Trying URL: {base_url}")
                
                try:
                    # Load the page
                    self.driver.get(base_url)
                    time.sleep(randint(4, 7))  # Longer random delay to avoid detection
                    
                    # Save page source for debugging
                    with open('debug_page_source.html', 'w', encoding='utf-8') as f:
                        f.write(self.driver.page_source)
                    
                    # Debug output - Count reviews explicitly with multiple selectors
                    review_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                        '[data-hook="review"], .review, .a-section.review')
                    self.logger.info(f"Found {len(review_elements)} review elements with primary selectors")
                    
                    # Try alternative selectors if no reviews found
                    if not review_elements:
                        self.logger.info("Trying alternative CSS selectors")
                        review_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                            '.review-views-content, .review-data, .reviews-content, div[id^="customer_review-"]')
                        self.logger.info(f"Found {len(review_elements)} review elements with alternative selectors")
                    
                    # Try clicking on reviews tab if available
                    if not review_elements:
                        try:
                            review_tab = self.driver.find_element(By.CSS_SELECTOR, 
                                '#customerReviewsTab, #reviews-medley-footer a, a[href*="customerReviews"]')
                            review_tab.click()
                            time.sleep(3)
                            
                            # Check for reviews again
                            review_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                                '[data-hook="review"], .review, .a-section.review, div[id^="customer_review-"]')
                            self.logger.info(f"Found {len(review_elements)} review elements after clicking review tab")
                        except Exception as e:
                            self.logger.info(f"Could not click review tab: {str(e)}")
                    
                    # Still no reviews found, try another approach with direct parent container
                    if not review_elements:
                        self.logger.info("Trying direct parent container selectors")
                        review_elements = self.driver.find_elements(By.CSS_SELECTOR, 
                            '#cm_cr-review_list > div, div.review, .a-section.celwidget')
                        self.logger.info(f"Found {len(review_elements)} potential review containers")
                    
                    if review_elements:
                        self.logger.info(f"Processing {len(review_elements)} reviews")
                        
                        for idx, review in enumerate(review_elements):
                            try:
                                # Get HTML of this review for debugging
                                review_html = review.get_attribute('outerHTML')
                                with open(f'review_{idx}_debug.html', 'w', encoding='utf-8') as f:
                                    f.write(review_html)
                                
                                # More flexible extraction with multiple fallback selectors
                                try:
                                    rating_elem = None
                                    for selector in [
                                        '[data-hook="review-star-rating"]', 
                                        '[data-hook="cmps-review-star-rating"]', 
                                        '.a-icon-alt',
                                        'i.a-icon-star',
                                        '.a-icon-star span'
                                    ]:
                                        try:
                                            rating_elem = review.find_element(By.CSS_SELECTOR, selector)
                                            if rating_elem:
                                                break
                                        except:
                                            continue
                                    
                                    rating = None
                                    if rating_elem:
                                        rating_text = rating_elem.text
                                        if 'out of' in rating_text:
                                            rating = rating_text.split(' out of')[0]
                                        elif 'stars' in rating_text.lower():
                                            rating = rating_text.split('stars')[0].strip()
                                        elif 'star' in rating_text.lower():
                                            rating = rating_text.split('star')[0].strip()
                                        else:
                                            rating = rating_text
                                    else:
                                        rating = "Not found"
                                except Exception as e:
                                    self.logger.warning(f"Error extracting rating: {str(e)}")
                                    rating = "Unknown"
                                
                                try:
                                    title_elem = None
                                    for selector in [
                                        '[data-hook="review-title"]', 
                                        '.review-title', 
                                        '.a-size-base.review-title',
                                        'a[data-hook="review-title"]',
                                        '.a-size-base.a-link-normal.review-title a',
                                        'span[data-hook="review-title"]',
                                        'span.a-size-base.review-title'
                                    ]:
                                        try:
                                            title_elem = review.find_element(By.CSS_SELECTOR, selector)
                                            if title_elem:
                                                break
                                        except:
                                            continue
                                    
                                    title = title_elem.text.strip() if title_elem else "No title"
                                except Exception as e:
                                    self.logger.warning(f"Error extracting title: {str(e)}")
                                    title = "No title"
                                
                                try:
                                    text_elem = None
                                    for selector in [
                                        '[data-hook="review-body"]', 
                                        '.review-text', 
                                        '.a-size-base.review-text',
                                        'span[data-hook="review-body"]',
                                        'div[data-hook="review-body"]',
                                        '.a-row.a-spacing-small.review-data',
                                        'div.a-row.review-data',
                                        '.review-data span'
                                    ]:
                                        try:
                                            text_elem = review.find_element(By.CSS_SELECTOR, selector)
                                            if text_elem:
                                                break
                                        except:
                                            continue
                                    
                                    text = text_elem.text.strip() if text_elem else ""
                                except Exception as e:
                                    self.logger.warning(f"Error extracting review text: {str(e)}")
                                    text = ""
                                
                                try:
                                    date_elem = None
                                    for selector in [
                                        '[data-hook="review-date"]', 
                                        '.review-date',
                                        'span.a-size-base.a-color-secondary.review-date',
                                        'span[data-hook="review-date"]'
                                    ]:
                                        try:
                                            date_elem = review.find_element(By.CSS_SELECTOR, selector)
                                            if date_elem:
                                                break
                                        except:
                                            continue
                                    
                                    date = date_elem.text if date_elem else "Unknown date"
                                except Exception as e:
                                    self.logger.warning(f"Error extracting date: {str(e)}")
                                    date = "Unknown date"
                                
                                try:
                                    verified = False
                                    for selector in [
                                        '[data-hook="avp-badge"]', 
                                        '.a-size-mini.a-color-state',
                                        'span.a-size-mini.a-color-state',
                                        'span[data-hook="avp-badge"]',
                                        '.a-row.a-spacing-mini span:contains("Verified Purchase")'
                                    ]:
                                        try:
                                            if review.find_elements(By.CSS_SELECTOR, selector):
                                                verified = True
                                                break
                                        except:
                                            continue
                                except Exception:
                                    verified = False
                                
                                try:
                                    reviewer_elem = None
                                    for selector in [
                                        '.a-profile-name', 
                                        '.review-byline .a-link-normal',
                                        'span.a-profile-name',
                                        'div.a-profile-content span.a-profile-name'
                                    ]:
                                        try:
                                            reviewer_elem = review.find_element(By.CSS_SELECTOR, selector)
                                            if reviewer_elem:
                                                break
                                        except:
                                            continue
                                    
                                    reviewer = reviewer_elem.text if reviewer_elem else "Anonymous"
                                except Exception as e:
                                    self.logger.warning(f"Error extracting reviewer: {str(e)}")
                                    reviewer = "Anonymous"
                                
                                # Ensure all required fields are present
                                review_data = {
                                    'product_id': asin,
                                    'rating': rating if rating else "Not available",
                                    'title': title if title else "No title",
                                    'text': text if text else "No review text provided",
                                    'date': date if date else "Unknown date",
                                    'verified': verified,
                                    'reviewer': reviewer if reviewer else "Anonymous"
                                }
                                
                                # Log complete review data for debugging
                                self.logger.info(f"Review {idx} data: {review_data}")
                                
                                # Only add if we have text
                                if review_data['text'] and review_data['text'] != "No review text provided":
                                    reviews.append(review_data)
                                    
                            except Exception as e:
                                self.logger.error(f"Error extracting review {idx} data: {str(e)}")
                                continue
                        
                        # Save all reviews immediately to a debug file
                        if reviews:
                            with open('all_reviews_debug.json', 'w', encoding='utf-8') as f:
                                json.dump(reviews, f, ensure_ascii=False, indent=2)
                            self.logger.info(f"Saved {len(reviews)} reviews to debug file")
                        
                        if reviews:  # Only break if we actually got reviews with text
                            break  # Successfully found reviews, exit URL pattern loop
                    
                except Exception as e:
                    self.logger.error(f"Error accessing URL {base_url}: {str(e)}")
                    continue
            
            self.logger.info(f"Final review count: {len(reviews)}")
            return reviews
            
        finally:
            self.driver.quit()
    
    def save_reviews(self, reviews, filename):
        """Save scraped reviews to CSV and JSON files"""
        try:
            if not reviews:
                self.logger.warning("No reviews to save!")
                return
                
            # Save as CSV
            df = pd.DataFrame(reviews)
            csv_file = f"{filename}.csv"
            df.to_csv(csv_file, index=False)
            self.logger.info(f"Saved {len(reviews)} reviews to {csv_file}")
            
            # Save as JSON
            json_file = f"{filename}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(reviews, f, ensure_ascii=False, indent=2)
            self.logger.info(f"Saved {len(reviews)} reviews to {json_file}")
            
        except Exception as e:
            self.logger.error(f"Error saving reviews: {str(e)}")