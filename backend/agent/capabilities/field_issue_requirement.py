"""
Field Issue & Requirement Management Capability
"""
from backend.models import Region, IntentType
from backend.database import FieldIssueRequirementDB
from backend.integrations import get_quality_connector
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Dict, List
import datetime
import re

class FieldIssueRequirementCapability:
    """
    Handle Field Issues, Enhancement Requests, and Component Obsolescence
    following the ESAB Engineering workflow.
    """
    
    def __init__(self):
        self.ai_name = "Field Issue & Requirement Management Agent"
        self.ai_owner = "Ilamparithi B"
        self.version = "1.0"
        self.team_lead = "Suresh K"
        
    async def process(self, query: str, entities: Dict, region: Region, session: AsyncSession, knowledge_base) -> str:
        """Process structured requests or show progress analysis"""
        
        # 1. Check if user wants a progress summary
        if any(word in query.lower() for word in ['list', 'summary', 'progress', 'status', 'track']):
            return await self._get_progress_summary(session)
            
        from backend.utils.ollama_service import ollama_service
        
        system_prompt = f"""
You are the {self.ai_name} (Version {self.version}), owned by {self.ai_owner}.
Your core responsibilities are:
1. REQUEST INTAKE & CLASSIFICATION: Parse Field Issues, Enhancements, or Obsolescence.
2. ANALYSIS & RECOMMENDATION: Cross-reference known issues, suggest root causes, feasibility, or replacements.
3. TASK ASSIGNMENT: Assign to the correct expert based on the matrix.
4. FOLLOW-UP & TRACKING: Define SLAs and follow-up schedules.

TEAM MEMBER MATRIX:
- Ilamparithi B: Software / AI Owner (Firmware, Software, CAN, Control Logic, Unclassified)
- Suresh K: Team Leader (Escalations, Critical decisions)
- Gurumoorthy: Electrical (Circuit, Power supply, Wiring)
- Suresh: Mechanical (Fit/Tolerance, Structure, Assembly)
- Neetish: Production (Process, Manufacturability)
- Sridevi: Components (Obsolescence, BOM, Sourcing)
- Avinash: EMI/EMC (Compliance, Interference)

ASSIGNMENT RULES:
- Span multiple domains? Primary owner + CC secondary.
- Critical/High? Always CC Suresh K.
- Always CC Ilamparithi B on ALL requests.
- Obsolescence? Sridevi + Domain Expert.
- Enhancement? Ilamparithi B + Domain Expert + Neetish.
- Field Issues? Based on root cause domain.
- Unclassified? Route to Ilamparithi B.

SLA TIMELINES:
- Critical: 2h Response, 24h Res, Escalate Suresh K immediately.
- High: 4h Response, 3d Res, Escalate Suresh K after 1d.
- Medium: 1d Response, 7d Res, Escalate Suresh K after 4d.
- Low: 2d Response, 15d Res, Escalate Suresh K after 10d.

INPUT FORMAT EXPECTED:
- Request Type
- Region
- Product/Platform
- Description
- Reported By
- Date Reported

OUTPUT FORMAT:
- Request ID (REQ-YYYY-MM-[001 incremental])
- Classification Summary (Type | Region | Priority | Affected Product | Severity)
- Analysis Report (Root cause/Feasibility/Impact)
- Recommended Action Plan
- Task Assignment Details (Assignee, CCs, Deadlines)
- Email Draft (Assignment Email)
- Follow-up Schedule

Provide the response in clear Markdown. 

CRITICAL: The "Email Draft" MUST follow this EXACT template below:

---
Subject: [Request ID] - [Request Type] - [Product/Platform] - Action Required

Body:
Hi [Assignee Name],

A new [Request Type] has been received and assigned to you for action.

Request ID      : [Request ID]
Region          : [Region]
Product         : [Product/Platform]
Priority        : [Critical / High / Medium / Low]
Reported By     : [Name / Team]
Date Reported   : [DD-MM-YYYY]
Deadline        : [DD-MM-YYYY based on SLA]

Issue/Requirement Summary:
[Brief description of the issue or requirement]

Analysis Findings:
[AI-generated analysis and root cause hypothesis]

Action Items:
1. [Action 1]
2. [Action 2]
3. [Action 3]

Expected Deliverables:
[What needs to be shared back and by when]

Please acknowledge this email and share your initial assessment
by [Date/Time].

Regards,
Field Issue & Requirement Management Agent
AI Owner: Ilamparithi B
---

Current Date: {datetime.datetime.now().strftime('%d-%m-%Y')}
"""
        
        prompt = f"New Request to process:\n\n{query}"
        
        response = await ollama_service.generate_response(prompt, system_prompt)
        
        if not response:
            return "Error: Could not process the request using the AI service."
            
        # Log the request for tracking
        await self._log_request(query, response, session)
            
        return response.strip()

    async def _log_request(self, query: str, response: str, session: AsyncSession):
        """Parse query and response to log the request in database and create a Quality ticket"""
        try:
            # Extract from Query
            req_type = re.search(r'Request Type\s*:\s*([^\n\r]+)', query, re.I)
            region = re.search(r'Region\s*:\s*([^\n\r]+)', query, re.I)
            product = re.search(r'Product/Platform\s*:\s*([^\n\r]+)', query, re.I)
            reported_by = re.search(r'Reported By\s*:\s*([^\n\r]+)', query, re.I)
            date_str = re.search(r'Date Reported\s*:\s*(\d{2}-\d{2}-\d{4})', query, re.I)
            desc_match = re.search(r'Description\s*:\s*(.*?)(?=Reported By|Date Reported|$)', query, re.S | re.I)

            # Extract from Response
            req_id_match = re.search(r'Request ID\s*:\s*(REQ-\d{4}-\d{2}-\d+)', response, re.I)
            new_req_id = req_id_match.group(1) if req_id_match else f"REQ-{datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')}"

            priority = re.search(r'Priority\s*:\s*(Critical|High|Medium|Low)', response, re.I)
            deadline_str = re.search(r'Deadline\s*:\s*(\d{2}-\d{2}-\d{4})', response, re.I)
            assignee = re.search(r'Hi\s+([^\n\r,]+)', response, re.I)

            # Formats
            date_reported = datetime.datetime.strptime(date_str.group(1), "%d-%m-%Y") if date_str else datetime.datetime.utcnow()
            deadline = datetime.datetime.strptime(deadline_str.group(1), "%d-%m-%Y") if deadline_str else (date_reported + datetime.timedelta(days=7))

            # Upsert logic
            existing_result = await session.execute(
                select(FieldIssueRequirementDB).where(FieldIssueRequirementDB.request_id == new_req_id)
            )
            existing_log = existing_result.scalar_one_or_none()

            if existing_log:
                existing_log.request_type = req_type.group(1).strip() if req_type else existing_log.request_type
                existing_log.region = region.group(1).strip() if region else existing_log.region
                existing_log.product = product.group(1).strip() if product else existing_log.product
                existing_log.priority = priority.group(1).strip() if priority else existing_log.priority
                existing_log.reported_by = reported_by.group(1).strip() if reported_by else existing_log.reported_by
                existing_log.date_reported = date_reported
                existing_log.deadline = deadline
                existing_log.assignee = assignee.group(1).strip() if assignee else existing_log.assignee
                existing_log.description = desc_match.group(1).strip() if desc_match else existing_log.description
                existing_log.timestamp = datetime.datetime.utcnow()
            else:
                new_log = FieldIssueRequirementDB(
                    request_id=new_req_id,
                    request_type=req_type.group(1).strip() if req_type else "Unknown",
                    region=region.group(1).strip() if region else "Global",
                    product=product.group(1).strip() if product else "Unknown",
                    priority=priority.group(1).strip() if priority else "Medium",
                    reported_by=reported_by.group(1).strip() if reported_by else "Unknown",
                    date_reported=date_reported,
                    deadline=deadline,
                    assignee=assignee.group(1).strip() if assignee else "Ilamparithi B",
                    description=desc_match.group(1).strip() if desc_match else "No description provided",
                    status="Open"
                )
                session.add(new_log)

                # ── Quality Ticket Creation ──────────────────────────────────────
                try:
                    qc = get_quality_connector()
                    qc.create_ticket(
                        title=f"[{new_req_id}] {req_type.group(1).strip() if req_type else 'Field Issue'} — {product.group(1).strip() if product else 'Unknown Product'}",
                        description=desc_match.group(1).strip()[:2000] if desc_match else query[:2000],
                        product=product.group(1).strip() if product else "Unknown",
                        region=region.group(1).strip() if region else "Global",
                        priority=priority.group(1).strip() if priority else "Medium",
                        assignee=assignee.group(1).strip() if assignee else "Ilamparithi B",
                    )
                except Exception:
                    pass  # Ticket creation is best-effort

            await session.commit()

        except Exception as e:
            import logging
            logging.error(f"Error logging request: {str(e)}")

    async def _get_progress_summary(self, session: AsyncSession) -> str:
        """Query database and return a graphical progress summary with Mermaid charts"""
        result = await session.execute(
            select(FieldIssueRequirementDB).order_by(FieldIssueRequirementDB.timestamp.desc())
        )
        requests = result.scalars().all()
        
        if not requests:
            return "## 📝 Progress Analysis\n\nNo requests tracked yet. Please submit a request in the structured format to begin tracking."
            
        # 🟢 Status Distribution Data
        status_counts = {"Open": 0, "In Progress": 0, "Resolved": 0}
        region_counts = {}
        for req in requests:
            status_counts[req.status] = status_counts.get(req.status, 0) + 1
            region_counts[req.region] = region_counts.get(req.region, 0) + 1
            
        response = "## 📊 Field Issue & Requirement Progress Analysis\n\n"
        
        # 🟢 Graphical Section (Mermaid)
        response += "### 📈 Overview Charts\n\n"
        response += "```mermaid\n"
        response += "pie title Status Distribution\n"
        for label, count in status_counts.items():
            if count > 0:
                response += f'    "{label}" : {count}\n'
        response += "```\n\n"
        
        response += "```mermaid\n"
        response += "pie title Regional Distribution\n"
        for label, count in region_counts.items():
            response += f'    "{label}" : {count}\n'
        response += "```\n\n"
        
        # 🟢 Detailed Tracking Board
        response += "### 📋 Detailed Tracking Board\n\n"
        response += "| Request ID | Type | Region | Product | Priority | Assignee | Deadline | Status |\n"
        response += "|------------|------|--------|---------|----------|----------|----------|--------|\n"
        
        for req in requests:
            deadline_str = req.deadline.strftime("%d-%m-%Y")
            status_emoji = "🔵" if req.status == "Open" else ("🟡" if req.status == "In Progress" else "✅")
            response += f"| {req.request_id} | {req.request_type} | {req.region} | {req.product} | **{req.priority}** | {req.assignee} | {deadline_str} | {status_emoji} {req.status} |\n"
            
        response += "\n\n--- \n*Total Requests Logged: " + str(len(requests)) + "*"
        return response
