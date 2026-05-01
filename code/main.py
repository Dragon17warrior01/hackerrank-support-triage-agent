import pandas as pd
import os
import time
from tqdm import tqdm
from agent import process_ticket
from scraper import scrape_all

def run():
    if not os.path.exists("data/hackerrank/corpus.json"):
        print("Corpus not found. Scraping now...")
        scrape_all()
    else:
        print("Corpus found. Skipping scrape.")

    df = pd.read_csv("support_tickets/support_tickets.csv")
    print(f"Loaded {len(df)} tickets.")

    results = []
    for _, row in tqdm(df.iterrows(), total=len(df), desc="Processing tickets"):
        issue = str(row.get("Issue", "")).strip()
        subject = str(row.get("Subject", "")).strip()
        company = str(row.get("Company", "")).strip()
        if company == "nan":
            company = ""

        # Retry up to 3 times on rate limit errors
        for attempt in range(3):
            try:
                result = process_ticket(issue, subject, company)
                results.append(result)
                time.sleep(3)  # 3 sec gap between tickets = 29 calls safely spread out
                break
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower():
                    wait = 30 * (attempt + 1)
                    print(f"\nRate limit hit. Waiting {wait}s before retry...")
                    time.sleep(wait)
                else:
                    print(f"\nUnexpected error: {e}")
                    results.append({
                        "status": "Replied",
                        "product_area": "general_support",
                        "response": "Thank you for reaching out. Our team will assist you shortly.",
                        "justification": "Error during processing.",
                        "request_type": "product_issue"
                    })
                    break

    out_df = pd.DataFrame(results)
    out_df.columns = ["Status", "Product Area", "Response", "Justification", "Request Type"]
    os.makedirs("support_tickets", exist_ok=True)
    out_df.to_csv("support_tickets/output.csv", index=False)
    print(f"\nDone! Output saved to support_tickets/output.csv")
    print(out_df.head())

if __name__ == "__main__":
    run()