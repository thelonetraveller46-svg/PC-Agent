import os
import asyncio
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import AsyncSessionLocal, PCNDB, AuditLogDB
from backend.utils.ollama_service import ollama_service
from backend.models import Region
import json

logger = logging.getLogger(__name__)

# Simple dummy pdf extractor since we can't reliably load pypdf here without ensuring it
def extract_text(pdf_path):
    try:
        import pypdf
        reader = pypdf.PdfReader(pdf_path)
        return " ".join(page.extract_text() for page in reader.pages)
    except Exception as e:
        logger.error(f"Failed to read PDF: {e}")
        return ""

async def generate_pcn_json(text: str) -> dict:
    system_prompt = (
        "You are an expert component engineer reading Product Change Notices (PCNs).\n"
        "Extract the following information from the text and output ONLY valid JSON.\n"
        "Do not include markdown blocks or any other text.\n"
        "Schema:\n"
        "{\n"
        '  "pcn_id": "string",\n'
        '  "title": "string",\n'
        '  "component_id": "string",\n'
        '  "component_name": "string",\n'
        '  "issue_date": "YYYY-MM-DD",\n'
        '  "effective_date": "YYYY-MM-DD",\n'
        '  "description": "string",\n'
        '  "affected_products": ["string"],\n'
        '  "impact_level": "High" | "Medium" | "Low",\n'
        '  "recommended_action": "string"\n'
        "}"
    )
    
    prompt = f"Extract PCN details from this text:\n\n{text}"
    response = await ollama_service.generate_response(prompt, system_prompt)
    
    try:
        # Clean up if LM Studio wrapped it in markdown anyway
        clean_json = response.strip()
        if clean_json.startswith("```json"):
            clean_json = clean_json[7:]
        if clean_json.startswith("```"):
            clean_json = clean_json[3:]
        if clean_json.endswith("```"):
            clean_json = clean_json[:-3]
            
        return json.loads(clean_json)
    except Exception as e:
        logger.error(f"Failed to parse LLM JSON: {e}\nRaw: {response}")
        return None

async def process_new_pcns():
    """Background task to scan for new PCNs and process them"""
    pcn_dir = "./data/pcns"
    processed_dir = "./data/pcns/processed"
    
    os.makedirs(pcn_dir, exist_ok=True)
    os.makedirs(processed_dir, exist_ok=True)
    
    while True:
        try:
            for filename in os.listdir(pcn_dir):
                if not filename.endswith(".pdf"):
                    continue
                    
                filepath = os.path.join(pcn_dir, filename)
                logger.info(f"Processing new PCN: {filename}")
                
                text = extract_text(filepath)
                if not text:
                    continue
                    
                pcn_data = await generate_pcn_json(text)
                if not pcn_data:
                    continue
                    
                from backend.config import settings
                owner = settings.CAPABILITY_OWNERS.get("pcn_eol_analysis")
                logger.info(f"Drafting alert email to {owner['email']} for PCN {pcn_data.get('pcn_id')}")
                
                # Save to database
                async with AsyncSessionLocal() as session:
                    # Check if exists
                    from sqlalchemy import select
                    existing = await session.execute(
                        select(PCNDB).where(PCNDB.pcn_id == pcn_data.get('pcn_id', ''))
                    )
                    if not existing.scalar_one_or_none():
                        new_pcn = PCNDB(
                            pcn_id=pcn_data.get('pcn_id', 'UNKNOWN'),
                            title=pcn_data.get('title', 'Unknown PCN'),
                            component_id=pcn_data.get('component_id', ''),
                            component_name=pcn_data.get('component_name', ''),
                            issue_date=datetime.strptime(pcn_data.get('issue_date', '2025-01-01'), '%Y-%m-%d'),
                            effective_date=datetime.strptime(pcn_data.get('effective_date', '2025-01-01'), '%Y-%m-%d'),
                            description=pcn_data.get('description', ''),
                            affected_products=",".join(pcn_data.get('affected_products', [])),
                            impact_level=pcn_data.get('impact_level', 'Medium'),
                            recommended_action=pcn_data.get('recommended_action', ''),
                            affected_regions="Global"
                        )
                        session.add(new_pcn)
                        
                        # Add Audit Log entry (Phase 3)
                        audit_log = AuditLogDB(
                            action="PCN_PROCESSED",
                            record_id=new_pcn.pcn_id,
                            summary=f"New PCN processed: {new_pcn.title}",
                            metadata_json=json.dumps({
                                "impact_level": new_pcn.impact_level,
                                "component": new_pcn.component_id,
                                "filename": filename
                            })
                        )
                        session.add(audit_log)
                        
                        await session.commit()
                        logger.info(f"Successfully added PCN {new_pcn.pcn_id} and audit log entry")
                
                # Move to processed
                os.rename(filepath, os.path.join(processed_dir, filename))
                
        except Exception as e:
            logger.error(f"Error in PCN processor: {e}")
            
        await asyncio.sleep(60) # check every minute

def start_pcn_processor():
    asyncio.create_task(process_new_pcns())
