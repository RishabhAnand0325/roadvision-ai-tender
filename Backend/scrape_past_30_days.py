import imaplib
import email
import requests
from bs4 import BeautifulSoup, SoupStrainer
import json
import re
import datetime
import os
import time
import urllib3
from concurrent.futures import ThreadPoolExecutor, as_completed
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from email.utils import parsedate_to_datetime

# --- 1. CONFIGURATION ---
EMAIL_USER = "shubham@roadvision.ai"
EMAIL_PASS = "cpau skwy jpmy pzxi"
IMAP_SERVER = "imap.gmail.com"
TARGET_SENDER = "tenders@tenderdetail.com"

# FOLDER SETTINGS
DATA_FOLDER = "data"
MAX_WORKERS = 30 
DAYS_TO_SCRAPE = 30

# --- 2. OPTIMIZATIONS ---
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
session = requests.Session()
retry = Retry(total=3, backoff_factor=0.5)
adapter = HTTPAdapter(max_retries=retry, pool_connections=MAX_WORKERS, pool_maxsize=MAX_WORKERS)
session.mount('http://', adapter)
session.mount('https://', adapter)

# --- HELPER FUNCTIONS ---
def clean_text(text):
    if not text: return ""
    return re.sub(r'\s+', ' ', text.replace('\xa0', ' ')).strip()

def ensure_data_folder():
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
        print(f"mdir '{DATA_FOLDER}' created.")

# --- STEP 1: GET ALL LINKS FROM LAST 30 DAYS ---
def get_links_from_past_emails(days=30):
    """Fetches all tender links from emails received in the last N days."""
    print(f"📧 Connecting to {IMAP_SERVER}...")
    links_to_process = []
    
    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_USER, EMAIL_PASS)
        mail.select("inbox")

        # Calculate date range
        date_since = (datetime.date.today() - datetime.timedelta(days=days)).strftime("%d-%b-%Y")
        print(f"📅 Searching emails since: {date_since}")

        # Search for emails from sender SINCE the date
        search_criteria = f'(FROM "{TARGET_SENDER}" SINCE "{date_since}")'
        status, messages = mail.search(None, search_criteria)
        
        if status != "OK" or not messages[0]:
            print(f"❌ No emails found from {TARGET_SENDER} in the last {days} days.")
            return []

        email_ids = messages[0].split()
        print(f"📨 Found {len(email_ids)} emails. Processing...")

        for e_id in reversed(email_ids): # Start from newest
            _, msg_data = mail.fetch(e_id, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])
            
            # Parse Date
            try:
                email_date_obj = parsedate_to_datetime(msg["Date"])
                # Format date for filename (YYYY-MM-DD)
                date_str = email_date_obj.strftime("%Y-%m-%d")
                # Format for JSON (keep original or specific format)
                full_date_str = str(email_date_obj)
            except:
                date_str = f"unknown_{e_id.decode()}"
                full_date_str = str(datetime.datetime.now())

            # Parse Body for Link
            html_body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/html":
                        html_body = part.get_payload(decode=True).decode()
                        break
            else:
                html_body = msg.get_payload(decode=True).decode()

            if html_body:
                soup = BeautifulSoup(html_body, "html.parser")
                for a_tag in soup.find_all('a', href=True):
                    if "Click Here To View All" in a_tag.text:
                        link = a_tag['href']
                        links_to_process.append({
                            "filename_date": date_str,
                            "email_date": full_date_str,
                            "link": link
                        })
                        break
        
        return links_to_process

    except Exception as e:
        print(f"❌ Email Error: {e}")
        return []

# --- STEP 2: METADATA SCRAPER (FULL DETAILS) ---
def scrape_civil_works_metadata(url):
    """Scrapes the full metadata (ID, Value, Date) to match all_tenders_details.json format."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/91.0.4472.124 Safari/537.36'}
    try:
        response = session.get(url, headers=headers, timeout=30, verify=False)
        if response.status_code != 200: return []

        soup = BeautifulSoup(response.content, 'html.parser')
        container = soup.find('div', attrs={'class': 'container-fluid'})
        if not container: return []
        
        rows = container.find_all('div', attrs={'class': 'row'}, recursive=False)
        if not rows: return []
        
        all_blocks = rows[-1].find_all('div', attrs={'class': 'col-md-12'}, recursive=False)
        tenders_metadata = []

        for i in range(len(all_blocks)):
            block_text = all_blocks[i].text.strip()
            if "Civil Work" in block_text and "(" in block_text:
                if i + 1 < len(all_blocks):
                    tender_rows = all_blocks[i+1].find_all('div', attrs={'class': 'm-mainTR'})
                    
                    for idx, tr in enumerate(tender_rows):
                        try:
                            # 1. Extract Title
                            title_tag = tr.find('p', class_='m-r-td-title')
                            title = clean_text(title_tag.text) if title_tag else "N/A"
                            
                            # 2. Extract State
                            state_tag = tr.find('p', class_='m-td-state')
                            state = clean_text(state_tag.text) if state_tag else "N/A"
                            
                            # 3. Extract Details (ID, Value, Date)
                            briefs = tr.find_all('p', class_='m-td-brief')
                            tender_id, value, due_date = "N/A", "N/A", "N/A"
                            
                            if len(briefs) >= 3:
                                id_tag = briefs[0].find('strong')
                                if id_tag: tender_id = id_tag.text.replace("Tender ID :", "").strip()
                                value = briefs[1].text.replace("Tender Value :", "").strip()
                                due_date = briefs[2].text.replace("Due Date :", "").strip()

                            # 4. Extract URL
                            link_tag = tr.find('a', href=True)
                            detail_url = "https://www.tenderdetail.com" + link_tag['href'] if link_tag else None

                            if detail_url:
                                tenders_metadata.append({
                                    "_original_index": idx, # For sorting
                                    "tender_id": tender_id,
                                    "title": title,
                                    "state": state,
                                    "value": value,
                                    "due_date": due_date,
                                    "url": detail_url
                                })
                        except: continue
                break
        return tenders_metadata
    except: return []

# --- STEP 3: DEEP SCRAPER (WORKER) ---
def scrape_single_detail(tender_meta):
    url = tender_meta.get("url")
    
    # Structure exactly like all_tenders_details.json
    result = {
        "_index": tender_meta.get("_original_index"), 
        "metadata": tender_meta.copy(), 
        "details": {}
    }
    
    # Remove internal index from metadata output
    if "_original_index" in result["metadata"]: 
        del result["metadata"]["_original_index"]

    try:
        response = session.get(url, timeout=30, verify=False)
        if response.status_code != 200: 
            result["error"] = f"HTTP {response.status_code}"
            return result

        strainer = SoupStrainer('div', attrs={'class': 'tender-details-home'})
        try:
            soup = BeautifulSoup(response.content, 'lxml', parse_only=strainer)
        except:
            soup = BeautifulSoup(response.content, 'html.parser', parse_only=strainer)
            
        if not soup: return result

        for table in soup.find_all('table', recursive=True):
            txt = table.text.lower()
            name = "Other"
            if "tender notice" in txt: name = "Tender Notice"
            elif "tender details" in txt: name = "Tender Details"
            elif "key dates" in txt: name = "Key Dates"
            elif "contact" in txt: name = "Contact Info"
            elif "other detail" in txt: name = "Files"

            data = {}
            for row in table.find_all('tr'):
                cells = row.find_all('td')
                if len(cells) >= 2:
                    k, v = clean_text(cells[0].text), clean_text(cells[1].text)
                    if k and v: data[k] = v
            
            if name == "Files":
                files = [{"name": clean_text(a.text), "link": a['href']} for a in table.find_all('a', href=True)]
                if files: data["files"] = files

            result["details"][name] = data
        return result
    except Exception as e:
        result["error"] = str(e)
        return result

# --- MAIN LOOP ---
if __name__ == "__main__":
    ensure_data_folder()
    
    print(f"--- 🚀 STARTING 30-DAY SCRAPE CYCLE ---")
    
    # 1. Get List of Jobs (Dates + Links)
    jobs = get_links_from_past_emails(DAYS_TO_SCRAPE)
    
    if not jobs:
        print("🛑 No emails found.")
        exit()

    print(f"\n📋 Found {len(jobs)} daily links to process.")

    # 2. Process Each Day
    for job_idx, job in enumerate(jobs):
        file_date = job['filename_date']
        email_full_date = job['email_date']
        link = job['link']
        
        filename = os.path.join(DATA_FOLDER, f"{file_date}.json")
        
        # Check if already scraped
        if os.path.exists(filename):
            print(f"⏭️  Skipping {file_date} (File already exists)")
            continue

        print(f"\n[{job_idx+1}/{len(jobs)}] 🗓️  Processing Date: {file_date}")
        print(f"   🔗 Link: {link}")

        # A. Scrape Metadata (Full Format)
        tenders = scrape_civil_works_metadata(link)
        if not tenders:
            print("   ⚠️  No 'Civil Work' tenders found for this day.")
            continue
        
        print(f"   📊 Found {len(tenders)} tenders. Deep scraping...")

        # B. Deep Scrape in Parallel
        daily_results = []
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {executor.submit(scrape_single_detail, t): t for t in tenders}
            for future in as_completed(futures):
                daily_results.append(future.result())

        # C. Sort by original index to maintain order
        daily_results.sort(key=lambda x: x['_index'])
        for item in daily_results: del item['_index']

        # D. Save using exact requested format
        final_output = {
            "email_received_date": email_full_date,
            "scraped_at": str(datetime.datetime.now()),
            "total_tenders": len(daily_results),
            "tenders": daily_results
        }

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(final_output, f, indent=4, ensure_ascii=False)
        
        print(f"   💾 Saved {filename}")
        
    print("\n✅ All 30 days processed!")