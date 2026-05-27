from backend.agent.knowledge_base import KnowledgeBase

def final_report():
    kb = KnowledgeBase()
    results = kb.collection.get()
    
    unique_tags = set()
    for m in results['metadatas']:
        source = m.get('source', 'Unknown')
        tag = m.get('product_id', 'None')
        unique_tags.add((source, tag))
    
    print("\n--- Final Remote Support Verification ---")
    remote_files = ["Remote Manual.pdf", "FS 002 CAN", "MTA1", "AT1"]
    
    for source, tag in sorted(list(unique_tags), key=lambda x: str(x[0])):
        if any(rf in str(source) for rf in remote_files) or any(rf in str(tag) for rf in remote_files):
            print(f"Manual: {str(source):30} | Tagged Product: {str(tag)}")
    print("-" * 45)

if __name__ == "__main__":
    final_report()
