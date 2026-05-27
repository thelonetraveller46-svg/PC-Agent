import asyncio
import sys
import json
sys.path.insert(0, '.')
from backend.agent.pcn_processor import generate_pcn_json

mock_pcn_text = """
PRODUCT CHANGE NOTICE
PCN Number: PCN-90210
Date: March 9, 2026
Subject: EOL of Component 20AP1

Description:
This notice is to inform you that the PCB control board 20AP1 is reaching End of Life (EOL) due to supplier 
component shortages. The last time buy date is June 1, 2026.

Affected Products:
- Aristo U5000i
- Aristo Mig5000i

Recommended Action:
Replace with the new backwards-compatible board 20AP1-B. Firmware update required.

Impact: High
"""

async def main():
    print("Testing PCN Extraction with LM Studio...")
    result = await generate_pcn_json(mock_pcn_text)
    print("\nResult:")
    print(json.dumps(result, indent=2) if result else "Failed")

if __name__ == '__main__':
    asyncio.run(main())
