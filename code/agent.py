import os
import json
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from groq import Groq
from dotenv import load_dotenv

# -------------------------------
# Load environment variables
# -------------------------------
load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# -------------------------------
# Load corpus (ONLY provided data)
# -------------------------------
def load_corpus():
    documents = []
    companies = ["hackerrank", "claude", "visa"]

    for company in companies:
        file_path = f"data/{company}/corpus.json"

        if os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

                for item in data:
                    item["company"] = company
                    documents.append(item)

    return documents


CORPUS = load_corpus()

# -------------------------------
# Retrieval (company-specific)
# -------------------------------
def retrieve_documents(query, company, top_k=5):
    filtered_documents = []

    for doc in CORPUS:
        if doc["company"].lower() == company.lower():
            filtered_documents.append(doc)

    if len(filtered_documents) == 0:
        return []

    document_texts = []
    for doc in filtered_documents:
        combined_text = doc["title"] + " " + doc["content"]
        document_texts.append(combined_text)

    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
    tfidf_matrix = vectorizer.fit_transform(document_texts)

    query_vector = vectorizer.transform([query])
    similarity_scores = cosine_similarity(query_vector, tfidf_matrix).flatten()

    sorted_indices = similarity_scores.argsort()[::-1]

    top_documents = []
    for index in sorted_indices:
        score = similarity_scores[index]

        if score > 0.001:
            top_documents.append(filtered_documents[index])

        if len(top_documents) == top_k:
            break

    return top_documents


# -------------------------------
# Escalation logic (ROBUST)
# -------------------------------
def check_escalation(issue_text):
    issue_lower = issue_text.lower()

    # Identity theft
    if "identity" in issue_lower and "stolen" in issue_lower:
        return True, "High-risk issue detected: identity theft"

    # Fraud
    if "fraud" in issue_lower:
        return True, "High-risk issue detected: fraud"

    # Unauthorized transaction
    if "unauthorized" in issue_lower and ("transaction" in issue_lower or "charge" in issue_lower):
        return True, "High-risk issue detected: unauthorized transaction"

    # Card issues
    if "card" in issue_lower and ("stolen" in issue_lower or "cloned" in issue_lower):
        return True, "High-risk issue detected: card fraud"

    # Account hacked
    if "account" in issue_lower and "hacked" in issue_lower:
        return True, "High-risk issue detected: account breach"

    # Security vulnerability
    if "security" in issue_lower and "vulnerability" in issue_lower:
        return True, "High-risk issue detected: security vulnerability"

    # Data breach
    if "data" in issue_lower and "breach" in issue_lower:
        return True, "High-risk issue detected: data breach"

    # Legal
    if "legal" in issue_lower or "lawsuit" in issue_lower or "police" in issue_lower:
        return True, "High-risk issue detected: legal escalation"

    return False, ""


# -------------------------------
# Product area normalization
# -------------------------------
VALID_PRODUCT_AREAS = [
    "account_access",
    "billing",
    "interviews",
    "coding_challenges",
    "security",
    "community",
    "conversation_management",
    "general_support",
    "travel_support",
    "card_services",
    "fraud_protection"
]


def normalize_product_area(area):
    if area in VALID_PRODUCT_AREAS:
        return area
    return "general_support"


# -------------------------------
# LLM classification + response
# -------------------------------
def classify_and_generate(issue, subject, company, documents):

    context_text = ""

    if len(documents) > 0:
        for doc in documents:
            context_text += f"[{doc['company']}] {doc['title']}\n"
            context_text += doc["content"][:500] + "\n\n"
    else:
        context_text = "No relevant documentation found."

    prompt = f"""
You are a customer support triage assistant.

Ticket:
Issue: {issue}
Subject: {subject if subject else "N/A"}
Company: {company}

Support Documentation:
{context_text}

Instructions:
- request_type: product_issue, feature_request, bug, billing_issue, invalid
- product_area must be one of:
  account_access, billing, interviews, coding_challenges,
  security, community, conversation_management,
  general_support, travel_support, card_services, fraud_protection
- invalid ONLY if clearly unrelated

- Response must:
  - be 2-3 sentences
  - be helpful and grounded in documentation
  - avoid hallucination

Return ONLY JSON:
{{
  "request_type": "...",
  "product_area": "...",
  "is_valid": true,
  "response": "..."
}}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800
        )

        text = response.choices[0].message.content.strip()
        text = re.sub(r"```json|```", "", text).strip()

        return json.loads(text)

    except Exception as e:
        print("API ERROR:", e)
        return {
            "request_type": "product_issue",
            "product_area": "general_support",
            "is_valid": True,
            "response": "We recommend contacting official support for further assistance."
        }


# -------------------------------
# MAIN FUNCTION
# -------------------------------
def process_ticket(issue, subject, company):

    # Step 1: Query
    query = issue + " " + (subject if subject else "")

    # Step 2: Retrieve docs
    documents = retrieve_documents(query, company)

    # Step 3: Escalation check
    escalate, reason = check_escalation(issue)

    if escalate:
        return {
            "status": "Escalated",
            "product_area": "security",
            "response": "This issue has been escalated to a human support agent for further investigation.",
            "justification": reason,
            "request_type": "product_issue"
        }

    # Step 4: LLM response
    result = classify_and_generate(issue, subject, company, documents)

    # Step 5: Invalid handling
    if result.get("is_valid") is False:
        return {
            "status": "Replied",
            "product_area": "general_support",
            "response": "This request does not appear to be related to supported services.",
            "justification": "Detected as invalid request",
            "request_type": "invalid"
        }

    # Step 6: Normalize area
    area = normalize_product_area(result.get("product_area", "general_support"))

    # Step 7: Justification
    if len(documents) == 0:
        justification = "No relevant documentation found; provided best possible guidance."
    else:
        justification = f"Matched with {len(documents)} relevant support documents."

    # Step 8: Final output
    return {
        "status": "Replied",
        "product_area": area,
        "response": result.get("response", "Thank you for contacting support."),
        "justification": justification,
        "request_type": result.get("request_type", "product_issue")
    }