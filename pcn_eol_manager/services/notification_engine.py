from config import STAKEHOLDER_EMAILS

def notify_stakeholders(pcn_id, part_number, effective_date, assigned_to):
    """
    Mock notification engine. In a real app this uses smtplib to send emails.
    """
    print("\n" + "="*50)
    print("🚨 [ALERT] URGENT PCN NOTIFICATION 🚨")
    print("="*50)
    print(f"Sending Email to: {', '.join(STAKEHOLDER_EMAILS)}")
    print(f"Subject: Critical/High PCN Received - {pcn_id}")
    print(f"Body:")
    print(f"  Part Number: {part_number}")
    if effective_date:
        print(f"  Effective Date: {effective_date.strftime('%Y-%m-%d')}")
    print(f"  Assigned Engineer: {assigned_to}")
    print("  Please review the BOM impact and plan required firmware/hardware changes.")
    print("="*50 + "\n")
