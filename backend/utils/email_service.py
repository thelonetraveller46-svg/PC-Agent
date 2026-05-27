"""
Email utility for sending notifications to capability owners
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from backend.config import settings
import os

class EmailService:
    """Service to handle email notifications"""
    
    def __init__(self):
        # For a local/free solution, we'll log the emails to a file
        # In a real scenario, you would use SMTP settings
        self.log_file = "./data/email_logs.txt"
        os.makedirs("./data", exist_ok=True)

    async def send_notification(self, intent: str, query: str, answer: str, user_region: str):
        """
        Simulate sending an email to the capability owner
        """
        owner = settings.CAPABILITY_OWNERS.get(intent, settings.CAPABILITY_OWNERS["general_product_care"])
        
        subject = f"ACTION REQUIRED: Product Care Query - {intent.replace('_', ' ').title()}"
        
        email_body = f"""
Hello {owner['name']},

A new technical query has been processed by the Product Care Orchestrator Agent that requires your attention.

--------------------------------------------------
INTENT: {intent}
REGION: {user_region}
USER QUERY: {query}
--------------------------------------------------

AGENT RESPONSE SUMMARY:
{answer[:500]}... (see dashboard for full details)

--------------------------------------------------
Please review the full context in the Product Care Dashboard and take appropriate action.

Best regards,
Product Care Orchestrator Agent
"""
        
        # Log the "email"
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(f"\n{'='*50}\n")
            f.write(f"TO: {owner['email']} ({owner['role']})\n")
            f.write(f"SUBJECT: {subject}\n")
            f.write(f"BODY:\n{email_body}\n")
            f.write(f"{'='*50}\n")
            
        print(f"📧 Email notification sent to {owner['name']} ({owner['email']})")
        
        return {
            "status": "success",
            "recipient": owner['name'],
            "email": owner['email'],
            "message": "Notification successfully logged/sent"
        }

email_service = EmailService()
