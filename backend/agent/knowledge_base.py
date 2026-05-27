"""
Knowledge base for engineering knowledge retrieval using vector search
"""
import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict
import os

class KnowledgeBase:
    """Simple vector-based knowledge retrieval system"""
    
    def __init__(self, persist_directory: str = "./data/knowledge_db"):
        self.persist_directory = persist_directory
        self.is_indexing = False
        self.indexing_progress = {"total": 0, "processed": 0, "current_file": ""}
        os.makedirs(persist_directory, exist_ok=True)
        
        # Initialize Persistent ChromaDB client
        self.client = chromadb.PersistentClient(path=persist_directory)
        
        # Get or create documentation collection
        self.collection_name = "product_care_knowledge"
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Product Care engineering knowledge base"}
        )
        
        # Get or create field failures collection
        self.ff_collection_name = "field_failures"
        self.ff_collection = self.client.get_or_create_collection(
            name=self.ff_collection_name,
            metadata={"description": "Historical field failure tickets and root causes"}
        )
        # Get or create document registry collection (for Manual-Intelligence System)
        self.registry_collection_name = "document_registry"
        self.registry_collection = self.client.get_or_create_collection(
            name=self.registry_collection_name,
            metadata={"description": "Registry of technical documents and their structure"}
        )
    
    def add_documents(self, documents: List[Dict[str, str]]):
        """
        Add documents to knowledge base
        
        Args:
            documents: List of dicts with 'id', 'text', and 'metadata'
        """
        ids = [doc['id'] for doc in documents]
        texts = [doc['text'] for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]
        
        self.collection.add(
            ids=ids,
            documents=texts,
            metadatas=metadatas
        )
    
    def search(self, query: str, n_results: int = 5, where: Dict = None) -> List[Dict]:
        """
        Search knowledge base for relevant information with optional filtering
        
        Args:
            query: Search query
            n_results: Number of results to return
            where: Metadata filter dictionary for ChromaDB
            
        Returns:
            List of relevant documents with metadata
        """
        try:
            query_params = {
                "query_texts": [query],
                "n_results": n_results
            }
            if where:
                query_params["where"] = where
                
            results = self.collection.query(**query_params)
            
            if not results['documents'] or not results['documents'][0]:
                return []
            
            # Format results
            import re
            formatted_results = []
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                clean_text = re.sub(r'^\[Document:.*?\]\n+', '', doc).strip()
                source = metadata.get('source', 'Unknown Source')
                formatted_text = f"**📄 Source: {source}**\n> " + clean_text.replace('\n', '\n> ')
                
                formatted_results.append({
                    'text': doc,
                    'clean_text': clean_text,
                    'formatted_text': formatted_text,
                    'metadata': metadata,
                    'distance': results['distances'][0][i] if 'distances' in results else 0.0
                })
            
            return formatted_results
        except Exception as e:
            print(f"Knowledge base search error: {e}")
            return []
            
    def add_field_failures(self, documents: List[Dict[str, str]]):
        """Add field failure tickets to the semantic search vector DB."""
        if not documents:
            return
            
        ids = [doc['id'] for doc in documents]
        texts = [doc['text'] for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]
        
        self.ff_collection.upsert(
            ids=ids,
            documents=texts,
            metadatas=metadatas
        )

    def search_field_failures(self, query: str, n_results: int = 5, where: Dict = None) -> List[Dict]:
        """Search historical field failures."""
        try:
            query_params = {
                "query_texts": [query],
                "n_results": n_results
            }
            if where:
                query_params["where"] = where
                
            results = self.ff_collection.query(**query_params)
            
            if not results['documents'] or not results['documents'][0]:
                return []
            
            import re
            formatted_results = []
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                clean_text = re.sub(r'^\[Document:.*?\]\n+', '', doc).strip()
                source = metadata.get('source', 'Unknown Source')
                formatted_text = f"**📄 Source: {source}**\n> " + clean_text.replace('\n', '\n> ')
                
                formatted_results.append({
                    'text': doc,
                    'clean_text': clean_text,
                    'formatted_text': formatted_text,
                    'metadata': metadata,
                    'distance': results['distances'][0][i] if 'distances' in results else 0.0
                })
            
            return formatted_results
        except Exception as e:
            print(f"Field failure search error: {e}")
            return []
            
    def get_capability_context(self, query: str, entities: Dict, max_results: int = 2) -> List[Dict]:
        """
        Helper method for capabilities to get strictly relevant context.
        Applies product filtering and distance thresholds to prevent 
        random product manuals from bleeding into unrelated queries.
        """
        where = None
        if entities and entities.get('product_ids'):
            where = {"product_id": entities['product_ids'][0]}
            
        results = self.search(query, n_results=max_results * 2, where=where)
        
        filtered = []
        for r in results:
            if r.get('distance', 1.0) > 1.2:
                continue
            
            if not entities or not entities.get('product_ids'):
                # RELAXED: If no product specified, don't necessarily skip product chunks
                # just lower their priority or keep them if they are high confidence.
                pass
                    
            filtered.append(r)
            
        return filtered[:max_results]
    
    def _split_error_table(self, content, section_meta):
        """
        Robustly split error tables while removing page headers, footers, and chapter headings
        that might otherwise fragment the entries.
        """
        import re
        
        # 1. Clean the text of standard ESAB PDF artifacts
        # Matches footer like: "0460 896 601 - 72 - ? ESAB AB 2024"
        footer_pat = re.compile(r'\n\d{3,4}\s+\d{3,4}\s+\d{3,4}.*?ESAB AB \d{4}', re.IGNORECASE)
        # Matches header like: "--- PAGE 70 ---" or "10 TOOLS" (Must be ALL CAPS to avoid deleting error codes)
        header_pat = re.compile(r'\n(?:--- PAGE \d+ ---|\d{1,2}\s+[A-Z\s]{4,})')
        
        text = footer_pat.sub('\n', content)
        text = header_pat.sub('\n', text)
        
        # 2. Match Atomic Entries
        # This regex handles two ESAB formats:
        #   U82 style:      "15 Message lost in bus communication" or "28 – Stack overflow"
        #   Renegade style:  "Err 1 Temperature fault"
        # Also handles descriptions starting with abbreviations: "Err 7 OCV fault"
        # We find ALL such starts and treat everything between them as one entry.
        entry_starts = list(re.finditer(r'(?:\n|^)(?:Err\s+)?(\d{1,3})\s+(?:[-–—:]\s*)?([A-Z][A-Za-z].*?)(?=\n|$)', text))
        
        if not entry_starts:
            return []
            
        chunks = []
        for i in range(len(entry_starts)):
            error_num = entry_starts[i].group(1)
            start_pos = entry_starts[i].start()
            # The entry goes until the next entry start or the end of the text
            end_pos = entry_starts[i+1].start() if i+1 < len(entry_starts) else len(text)
            
            entry_body = text[start_pos:end_pos].strip()
            
            # Final sanity check to avoid page bleed (skip if it's just a chapter number)
            if re.match(r'^\d{1,2}\s+[A-Z]{3,}', entry_body):
                continue
                
            if len(entry_body) > 10:
                chunks.append({
                    'text': entry_body,
                    'metadata': {
                        'chapter': section_meta.get('chapter', 'General'),
                        'section': section_meta.get('section', 'General'),
                        'subsection': 'Error code descriptions',
                        'heading': f"Error {error_num}",
                        'chunk_type': 'error_code',
                        'error_number': error_num
                    }
                })
        
        return chunks

    def _chunk_text_hierarchical(self, text, filename):
        """
        Split text into chunks preserving heading hierarchy.
        SPECIAL: Error code tables are split into one chunk per error entry.
        """
        import re
        chunks = []
        if not text:
            return chunks

        text = re.sub(r' {3,}', '\t', text)

        heading_pattern = re.compile(r'\n(?:(\d{1,2})\s+([A-Z][A-Z\s]+)|(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)\s+([A-Z].*?))\s*(?=\n)')

        current_chapter = "General"
        current_section = "General" 
        current_subsection = "General"
        current_heading_text = "General"

        headings = list(heading_pattern.finditer(text))
        
        sections_to_process = []
        last_pos = 0
        for match in headings:
            sections_to_process.append({
                'text': text[last_pos:match.start()],
                'chapter': current_chapter,
                'section': current_section,
                'subsection': current_subsection,
                'heading': current_heading_text
            })
            
            level_code = match.group(1) or match.group(3)
            level_text = (match.group(2) or match.group(4)).strip()
            
            parts = level_code.split('.')
            if len(parts) == 1:
                current_chapter = f"{level_code} {level_text}"
                current_section = "General"
                current_subsection = "General"
            elif len(parts) == 2:
                current_section = f"{level_code} {level_text}"
                current_subsection = "General"
            else:
                current_subsection = f"{level_code} {level_text}"
                
            current_heading_text = f"{level_code} {level_text}"
            last_pos = match.start()

        sections_to_process.append({
            'text': text[last_pos:],
            'chapter': current_chapter,
            'section': current_section,
            'subsection': current_subsection,
            'heading': current_heading_text
        })

        chunk_size = 1200
        overlap = 200
        
        for sec in sections_to_process:
            content = sec['text'].strip()
            if not content:
                continue
            
            # === ERROR TABLE DETECTION ===
            is_error_section = bool(
                re.search(r'[Ee]rror code\s+[Dd]escription', content) or
                re.search(r'[Ff]ault code\s+[Dd]escription', content) or
                'error code descriptions' in sec.get('heading', '').lower() or
                'error codes' in sec.get('chapter', '').lower() or
                'fault code' in sec.get('heading', '').lower() or
                'error log' in sec.get('section', '').lower() or
                'fault codes' in sec.get('chapter', '').lower()
            )
            
            if is_error_section:
                error_chunks = self._split_error_table(content, sec)
                if error_chunks:
                    chunks.extend(error_chunks)
            
            # Standard chunking (always done)
            start = 0
            idx = 0
            while start < len(content):
                end = start + chunk_size
                if end < len(content):
                    boundary = -1
                    search_start = start + int(chunk_size * 0.7)
                    for sep in ('\n\n', '.\n', '. '):
                        b_idx = content.rfind(sep, search_start, end)
                        if b_idx != -1:
                            boundary = b_idx + len(sep)
                            break
                    if boundary > start:
                        end = boundary

                chunk_text = content[start:end].strip()
                if chunk_text:
                    chunk_type = "technical_reference"
                    if is_error_section or re.search(r'[eE]rror [cC]ode [dD]escriptions', chunk_text):
                        chunk_type = "error_code"
                    elif re.search(r'\b1\.\s+[A-Z]|\bStep\s+\d', chunk_text):
                        chunk_type = "procedure"
                    elif re.search(r'\b[sS]ettings\b|\b[pP]arameter\b|\b[cC]onfiguration\b', chunk_text):
                        chunk_type = "setting"
                    elif "contents" in chunk_text.lower()[:200]:
                        chunk_type = "manual_navigation"

                    chunks.append({
                        'text': chunk_text,
                        'metadata': {
                            'chapter': sec['chapter'],
                            'section': sec['section'],
                            'subsection': sec['subsection'],
                            'heading': sec['heading'],
                            'chunk_type': chunk_type
                        }
                    })
                
                start = end - overlap
                idx += 1
                if start >= len(content):
                    break

        return chunks

    def extract_text_from_pdf(self, filepath: str) -> str:
        """
        Extract text content from a PDF file using pypdf.
        Ensures clear page boundaries to help the chunker.
        """
        import pypdf
        try:
            reader = pypdf.PdfReader(filepath)
            text = ""
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += f"\n--- PAGE {i+1} ---\n{page_text}\n"
            return text
        except Exception as e:
            print(f"Error extracting PDF text from {filepath}: {e}")
            return ""

    def load_documents_from_directory(self, directory: str = "./data/knowledge"):
        """
        Scan a directory for .txt, .md, and .pdf files and add them to the knowledge base
        """
        if not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)
            return

        self.is_indexing = True
        documents = []
        all_extensions = (".txt", ".md", ".pdf")
        
        files_to_process = [f for f in os.listdir(directory) if f.lower().endswith(all_extensions)]
        self.indexing_progress["total"] = len(files_to_process)
        self.indexing_progress["processed"] = 0

        print(f"📂 Scanning {len(files_to_process)} files in {directory}...")
        
        for filename in files_to_process:
            self.indexing_progress["current_file"] = filename
            filepath = os.path.join(directory, filename)
            print(f"⏳ Processing [{self.indexing_progress['processed']+1}/{len(files_to_process)}]: {filename}...")
            try:
                text = ""
                if filename.lower().endswith(".pdf"):
                    text = self.extract_text_from_pdf(filepath)
                else:
                    with open(filepath, "r", encoding="utf-8") as f:
                        text = f.read()
                
                if not text.strip():
                    continue
                
                # Heuristic to extract product ID from filename
                # e.g., "U82 Manual.pdf" -> "U82"
                # e.g., "Aristo Mig5000i Manual.pdf" -> "MIG5000"
                filename_prod = None
                import re
                
                # Heuristic to extract product ID from the new filename format:
                # Product_productname_variant_manual.pdf
                # Example: Product_Aristo_Mig5000i_Manual.pdf -> "ARISTO MIG5000I"
                # Example: Product_U6_Servicemanual.pdf -> "U6"
                name_without_ext = os.path.splitext(filename)[0]
                if name_without_ext.lower().startswith("product_"):
                    parts = name_without_ext.split("_")
                    # parts[0] is 'Product'
                    # parts[-1] is usually 'Manual' or 'Servicemanual'
                    if len(parts) > 2 and parts[-1].lower() in ('manual', 'servicemanual'):
                        # Join everything in between
                        filename_prod = " ".join(parts[1:-1]).upper()
                    elif len(parts) > 1:
                        filename_prod = " ".join(parts[1:]).upper()
                
                # Fallback pattern for older files or chunk scanning
                # Captures: U82, Warrior 400, Aristo Mig, etc.
                # NEW REFINED REGEX: Supports alphanumeric without requiring space after prefix
                pref_list = "U|W|MA|MIG|SAVAGE|WARRIOR|ARISTO|REBEL|RENEGADE|FEED|REMOTE|MTA|AT|RA|FS|M|ET|EMP|PAP"
                prod_pattern = rf'\b(?:{pref_list})(\d*[A-Z]*i?)\b|\b(?:REBEL|REMOTE|ARISTO|SAVAGE|WARRIOR)\b'
                
                if not filename_prod:
                    # Try to find a match in the filename
                    # Use first alphanumeric token if it matches our prefixes
                    prod_matches = re.finditer(prod_pattern, filename, re.IGNORECASE)
                    for pm in prod_matches:
                        filename_prod = pm.group(0).upper().strip().replace(" ", "")
                        break # Take FIRST valid product match
                    
                # === STEP 1: EXTRACT DOCUMENT METADATA ===
                import re
                doc_id_ref = "UNKNOWN"
                doc_title = filename.replace(".pdf", "").replace("_", " ")
                
                # Pattern for ESAB Reference Numbers (e.g., 0463 420 001)
                ref_pattern = r'\b\d{4}\s?\d{3}\s?\d{3}\b'
                ref_matches = re.findall(ref_pattern, text[:2000]) # Look in first 2000 chars
                if ref_matches:
                    doc_id_ref = ref_matches[0].replace(" ", "")
                elif "046" in filename: # Heuristic for filename with ref numbers
                    doc_id_ref = re.search(r'\d{10}', filename.replace(" ", ""))
                    if doc_id_ref:
                        doc_id_ref = doc_id_ref.group(0)

                # Split into chunks for better precision
                chunks = self._chunk_text_hierarchical(text, filename)
                
                # Track chapters/sections for the registry
                registry_sections = []
                seen_sections = set()
                
                for i, chunk_data in enumerate(chunks):
                    chunk = chunk_data['text']
                    hierarchy = chunk_data['metadata']
                    
                    doc_id = f"file_{filename.replace('.', '_')}_chunk_{i}"
                    
                    # Identify product ID for this specific chunk
                    chunk_prod = filename_prod
                    if not chunk_prod:
                        # Scan first 500 chars of chunk for model patterns
                        import re
                        text_matches = re.finditer(prod_pattern, chunk[:500], re.IGNORECASE)
                        for tm in text_matches:
                            chunk_prod = tm.group(0).upper().replace(" ", "")
                            break

                    # Prepend document provenance header with HIERARCHY
                    # This ensures the LLM sees exactly where in the manual this is from.
                    source_label = filename
                    if chunk_prod:
                        source_label = f"{filename} ({chunk_prod})"
                    
                    hierarchy_str = f"{hierarchy['chapter']} > {hierarchy['section']}"
                    if hierarchy['subsection'] != "General":
                        hierarchy_str += f" > {hierarchy['subsection']}"

                    chunk_with_header = f"[Source: {source_label} | {hierarchy_str} | Chunk {i+1}]\n{chunk}"

                    # Derive source_basename for filename-based filtering
                    source_basename = os.path.splitext(filename)[0].lower().strip()

                    metadata = {
                        'source': filename,
                        'source_basename': source_basename,
                        'category': hierarchy['chunk_type'],
                        'chunk_index': i,
                        'chapter': hierarchy['chapter'],
                        'section': hierarchy['section'],
                        'subsection': hierarchy['subsection'],
                        'heading': hierarchy['heading']
                    }
                    
                    if 'error_number' in hierarchy:
                        metadata['error_number'] = hierarchy['error_number']
                    
                    if chunk_prod:
                        metadata['product_id'] = chunk_prod
                        
                    # Track section for registry
                    section_key = f"{hierarchy['chapter']} > {hierarchy['section']}"
                    if section_key not in seen_sections:
                        seen_sections.add(section_key)
                        registry_sections.append({
                            'title': section_key,
                            'description': f"Covers {hierarchy['heading']}"
                        })

                    documents.append({
                        'id': doc_id,
                        'text': chunk_with_header,
                        'metadata': metadata
                    })

                # === REGISTER DOCUMENT ===
                import json
                self.add_to_registry(filename, {
                    'doc_name': doc_title,
                    'doc_id': doc_id_ref,
                    'product_coverage': filename_prod or "General ESAB",
                    'sections_json': json.dumps(registry_sections[:50]) # Limit to 50 sections for metadata size
                })
            except Exception as e:
                print(f"❌ Error processing file {filename}: {e}")
            
                self.indexing_progress["processed"] += 1

        if documents:
            print(f"💾 Committing {len(documents)} chunks to vector database...")
            self.add_documents(documents)
            print(f"✅ Indexing complete for {len(files_to_process)} files.")
        
        self.is_indexing = False
        self.indexing_progress["current_file"] = ""

    def add_to_registry(self, doc_id: str, metadata: dict):
        """Add or update a document in the registry."""
        self.registry_collection.upsert(
            ids=[doc_id],
            documents=[metadata.get('doc_name', doc_id)],
            metadatas=[metadata]
        )

    def search_registry(self, query: str) -> list:
        """Search the document registry."""
        results = self.registry_collection.query(query_texts=[query], n_results=10)
        formatted = []
        if results['documents'] and results['documents'][0]:
            for i, doc_name in enumerate(results['documents'][0]):
                meta = results['metadatas'][0][i]
                formatted.append({
                    'id': results['ids'][0][i],
                    'doc_name': doc_name,
                    'metadata': meta,
                    'distance': results['distances'][0][i] if 'distances' in results else 0.0
                })
        return formatted

    def initialize_with_sample_knowledge(self):
        """Initialize knowledge base with sample engineering knowledge and local files"""
        sample_docs = [
            {
                'id': 'kb001',
                'text': 'When replacing IGBT modules in power electronics, ensure thermal performance is equivalent or better. Key parameters: Vce(sat), switching losses, thermal resistance. Always perform thermal cycling tests (IEC 60068-2-14) and power cycling validation.',
                'metadata': {'category': 'power_electronics', 'topic': 'component_replacement'}
            },
            {
                'id': 'kb002',
                'text': ' "Hello Sridevi" PCN impact analysis checklist: 1) Identify all affected products and BOM positions, 2) Check regional certifications (UL, CE, CCC), 3) Validate electrical parameters, 4) Assess supply chain impact, 5) Determine test requirements based on change type.',
                'metadata': {'category': 'pcn_eol', 'topic': 'impact_analysis'}
            },
            {
                'id': 'kb003',
                'text': 'Component obsolescence management: Monitor NRND (Not Recommended for New Design) notices quarterly. Maintain approved alternate list (AAL). For critical components, secure last-time-buy inventory covering 5-year service commitment. Prioritize form-fit-function alternates.',
                'metadata': {'category': 'obsolescence', 'topic': 'management_strategy'}
            },
            {
                'id': 'kb004',
                'text': 'Field failure root cause analysis: Check for repeat patterns across regions. Common power module failures: thermal runaway (check cooling), overcurrent (verify load profiles), gate driver issues (EMI). Use Pareto analysis to prioritize actions.',
                'metadata': {'category': 'field_failure', 'topic': 'root_cause_analysis'}
            },
            {
                'id': 'kb005',
                'text': 'Test verification for component changes: Minor changes (same manufacturer/family) require delta testing. Major changes (different technology) require full qualification. Minimum delta tests: functional, thermal stress, EMC pre-scan, accelerated life testing (ALT).',
                'metadata': {'category': 'test_verification', 'topic': 'test_scope'}
            },
            {
                'id': 'kb006',
                'text': 'Regional certification requirements: North America (UL, CSA, FCC), Europe (CE, RoHS, REACH), Asia Pacific (CCC, PSE, KC). Component changes may require recertification if affecting safety circuits or EMC performance.',
                'metadata': {'category': 'general', 'topic': 'certifications'}
            },
            {
                'id': 'kb007',
                'text': 'Approved alternate components for power modules: COMP-1001 alternates: COMP-1005 (preferred, drop-in), COMP-1008 (requires PCB change). COMP-2001 alternates: COMP-2003 (same footprint). Always verify gate charge compatibility.',
                'metadata': {'category': 'obsolescence', 'topic': 'alternates'}
            },
            {
                'id': 'kb008',
                'text': 'Repeat failure criteria: Same failure mode occurring in >3 units within 6 months, or >5% field return rate for specific product variant. Triggers mandatory CAPA (Corrective and Preventive Action) and design review.',
                'metadata': {'category': 'field_failure', 'topic': 'repeat_failure_definition'}
            },
            {
                'id': 'kb009',
                'text': "Savage A40 Welding Helmet: Features a 100 x 50 mm (3.93 x 1.96 in.) viewing area with a wide field of vision. It has an optical class of 1/1/1/2 and provides shade range DIN 9-13. The helmet is equipped with four sensors for faster response and adjustable sensitivity/delay controls.",
                'metadata': {'category': 'product_knowledge', 'product_id': 'SAVAGE-A40'}
            },
            {
                'id': 'kb010',
                'text': "The Savage A40 helmet uses a replaceable CR2450 lithium battery. It also features an external grind mode button for easy switching between welding and grinding without removing the helmet. The lightweight shell (500g) is designed for high comfort during long welding sessions.",
                'metadata': {'category': 'product_knowledge', 'product_id': 'SAVAGE-A40'}
            }
        ]
        
        # Skip sample docs entirely if real PDFs exist in the knowledge directory.
        # Generic sample docs (IGBT, certifications, PCN checklists, etc.) pollute
        # vector-search results and cause inaccurate answers.
        knowledge_dir = "./data/knowledge"
        has_pdf_files = False
        if os.path.exists(knowledge_dir):
            has_pdf_files = any(
                f.lower().endswith('.pdf')
                for f in os.listdir(knowledge_dir)
            )

        if not has_pdf_files:
            # Only add sample docs when there are NO real PDF docs in the knowledge dir
            try:
                count = self.collection.count()
                if count == 0:
                    self.add_documents(sample_docs)
                    print(f"Initialized knowledge base with {len(sample_docs)} sample documents")
            except Exception:
                pass
        else:
            print(f"Found PDF files in {knowledge_dir} - skipping sample documents")

        # Always scan the knowledge directory for new/user documents (including PDFs)
        self.load_documents_from_directory(knowledge_dir)

    def rebuild_index(self):
        """Delete and rebuild the entire knowledge base index (useful after changing chunk params)"""
        try:
            self.client.delete_collection(self.collection_name)
            print(f"Deleted old collection '{self.collection_name}'")
        except Exception:
            pass
        
        try:
            self.client.delete_collection(self.registry_collection_name)
            print(f"Deleted old registry collection '{self.registry_collection_name}'")
        except Exception:
            pass

        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Product Care engineering knowledge base"}
        )
        self.registry_collection = self.client.get_or_create_collection(
            name=self.registry_collection_name,
            metadata={"description": "Registry of technical documents and their structure"}
        )
        self.initialize_with_sample_knowledge()
        print("Knowledge base rebuilt with new chunk parameters")
