"""Transparent keyword baseline; replace with trained TF-IDF for evaluation."""
import re
RULES={"Confidential":{"bank","salary","account number","passport","medical","diagnosis","ssn","aadhaar","tax return","password","private"},"Internal":{"internal","department","meeting minutes","exam schedule","student id","staff","draft report","college"}}
def predict(text):
    lower=re.sub(r"\s+"," ",text.lower()); scores={k:sum(1 for term in words if term in lower) for k,words in RULES.items()}
    if scores["Confidential"]: return "Confidential",min(.95,.62+.1*scores["Confidential"])
    if scores["Internal"]: return "Internal",min(.88,.58+.08*scores["Internal"])
    return "Public",.55
