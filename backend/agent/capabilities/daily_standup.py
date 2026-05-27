import logging
from typing import Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from backend.agent.knowledge_base import KnowledgeBase
from backend.models import Region
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class DailyStandupCapability:
    """Capability for handling daily standup updates and activity logging"""
    
    async def process(
        self,
        query: str,
        entities: Dict[str, Any],
        region: Region,
        session: AsyncSession,
        knowledge_base: KnowledgeBase
    ) -> str:
        """Process daily standup query using LLM extraction"""
        from backend.utils.ollama_service import ollama_service
        
        system_prompt = (
            "You are an assistant that extracts daily standup information from user messages. "
            "Extract 'yesterday_activity', 'today_activity', and 'blockers' from the following message. "
            "If any are not mentioned, put 'None'. "
            "Also try to guess the user's name if they mention it (e.g., 'This is John' or 'John: ...'), otherwise put 'Unknown'. "
            "Respond strictly in valid JSON format without markdown blocks, for example: "
            '{"user_name": "John", "yesterday_activity": "Fixed bug", "today_activity": "Write tests", "blockers": "None"}'
        )
        
        try:
            res = await ollama_service.generate_response(query, system_prompt)
            if not res:
                return "I'm sorry, I couldn't parse your standup update. Could you try rephrasing it?"
                
            # Clean up potential markdown formatting from LLM
            cleaned_res = res.strip()
            if cleaned_res.startswith('```json'):
                cleaned_res = cleaned_res[7:]
            if cleaned_res.startswith('```'):
                cleaned_res = cleaned_res[3:]
            if cleaned_res.endswith('```'):
                cleaned_res = cleaned_res[:-3]
                
            data = json.loads(cleaned_res.strip())
            
            raw_user_name = data.get("user_name", "Unknown")
            
            # Normalize name against registered team members
            user_name = "Team Member"
            if raw_user_name and raw_user_name.lower() not in ['unknown', 'none', '']:
                raw_name_lower = raw_user_name.lower().strip()
                members = ["Ilamparithi B", "Suresh K", "Gurumoorthy", "Suresh", "Neetish", "Sridevi", "Avinash"]
                
                # Check direct match
                matched = False
                for m in members:
                    if m.lower() == raw_name_lower:
                        user_name = m
                        matched = True
                        break
                
                if not matched:
                    # Check Suresh K specifically first before Suresh
                    if "suresh k" in raw_name_lower or "sureshk" in raw_name_lower:
                        user_name = "Suresh K"
                    elif "suresh" in raw_name_lower:
                        user_name = "Suresh"
                    else:
                        # Check substring of others
                        for m in members:
                            if m.lower() in raw_name_lower or raw_name_lower in m.lower():
                                user_name = m
                                matched = True
                                break
                        if not matched:
                            user_name = raw_user_name.title()
                
            yesterday_act = data.get("yesterday_activity", "None")
            today_act = data.get("today_activity", "None")
            blockers = data.get("blockers", "None")
            
            # Save to database
            from backend.database import DailyStandupDB
            new_standup = DailyStandupDB(
                user_name=user_name,
                date=datetime.utcnow().date(),
                yesterday_activity=yesterday_act,
                today_activity=today_act,
                blockers=blockers
            )
            session.add(new_standup)
            await session.commit()
            
            response_md = (
                f"**Standup recorded successfully for {user_name}.**\n\n"
                f"- **Yesterday:** {yesterday_act}\n"
                f"- **Today:** {today_act}\n"
                f"- **Blockers:** {blockers}\n\n"
                f"Your update has been logged in the Daily Standup Report."
            )
            return response_md
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM JSON for standup: {e}")
            return "I understood you wanted to log a standup, but I had trouble parsing the details. Please try formatting it clearly with Yesterday, Today, and Blockers."
        except Exception as e:
            logger.error(f"Error processing standup: {e}")
            return "There was an error saving your daily standup. Please try again later."
