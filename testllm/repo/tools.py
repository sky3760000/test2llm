    import os, re, json
    from typing import List, Dict
    from dotenv import load_dotenv
    load_dotenv()
    import requests

    from repo.vectorstore import build_vectorstore_from_texts
    from langchain_ollama import OllamaLLM, OllamaEmbeddings
    from langchain.chains import RetrievalQA
    from langchain.prompts import PromptTemplate
    from langchain_core.documents import Document

    # Configuration via env
    OLLAMA_LLM_MODEL = os.getenv('OLLAMA_LLM_MODEL', 'qwen2.5:14b')
    EMBED_MODEL = os.getenv('OLLAMA_EMBED_MODEL', 'nomic-embed-text:latest')

    # -------------------- Utility: fetch docs --------------------
    def fetch_financial_documents(company: str, quarters: int) -> List[Dict]:
        """Attempt to fetch or read financial reports and transcripts.
        The function will:
        - look in ./data/ for files (preferred)
        - otherwise attempt a best-effort fetch from screener.in (may need adjustment)

        Returns list of dicts: { 'filename': str, 'text': str, 'metadata': {...} }
        """
        docs = []
        data_dir = os.path.join(os.getcwd(), 'data')
        if os.path.exists(data_dir):
            for fname in os.listdir(data_dir):
                if fname.lower().endswith(('.txt','.md','.pdf')):
                    path = os.path.join(data_dir, fname)
                    try:
                        with open(path, 'r', encoding='utf-8') as f:
                            txt = f.read()
                    except Exception:
                        txt = ''
                    docs.append({'filename': fname, 'text': txt, 'metadata': {'source': fname}})
        # If no data files, try a simple download from screener.in (best-effort)
        if not docs:
            try:
                url = f'https://www.screener.in/company/{company}/consolidated/#documents'
                res = requests.get(url, timeout=10)
                if res.status_code == 200:
                    # crude split: take page as a document (you may want to parse links)
                    docs.append({'filename': 'screener_page', 'text': res.text, 'metadata': {'source': url}})
            except Exception:
                pass
        return docs

    # -------------------- Tool: FinancialDataExtractorTool --------------------
    def extract_financial_metrics(docs: List[Dict]) -> Dict:
        """A simple numeric extractor that looks for common financial metrics lines.
        Returns a dict of metrics aggregated across docs.
        """
        # naive patterns for numbers and keywords
        metrics = {'total_revenue': [], 'net_profit': [], 'operating_margin': []}
        num_re = re.compile(r"[\d,]+(?:\.\d+)?")
        keywords = {
            'total_revenue': ['total revenue','revenue','total income','net sales'],
            'net_profit': ['net profit','net income','profit after tax','pat'],
            'operating_margin': ['operating margin','ebit margin','operating profit margin']
        }
        for d in docs:
            text = d.get('text','').lower()
            lines = text.split('\n')
            for l in lines:
                for metric, keys in keywords.items():
                    for k in keys:
                        if k in l:
                            m = num_re.findall(l.replace('%',' '))
                            if m:
                                # pick first numeric as candidate
                                n = m[0].replace(',','')
                                try:
                                    val = float(n)
                                    metrics[metric].append({'value': val, 'line': l[:200], 'source': d.get('filename')})
                                except:
                                    pass
        # simple aggregation - median-like pick last value if present
        agg = {}
        for k,v in metrics.items():
            agg[k] = v[-1] if v else None
        return agg

    # -------------------- Tool: QualitativeAnalysisTool --------------------
    def qualitative_rag_analysis(docs: List[Dict], top_k: int = 3) -> Dict:
        """Build vectorstore from docs, run retrieval for thematic analysis, and summarize via LLM.
        Returns dict with themes, sentiment and excerpts.
        """
        texts = [d.get('text','')[:10000] for d in docs]  # truncate for safety
        metadatas = [d.get('metadata',{}) for d in docs]
        vectorstore = build_vectorstore_from_texts(texts, metadatas=metadatas)
        retriever = vectorstore.as_retriever(search_kwargs={'k': top_k})
        llm = OllamaLLM(model=OLLAMA_LLM_MODEL, temperature=0.2)
        prompt = PromptTemplate(input_variables=['context','question'], template='''You are an analyst. Given the context, summarize recurring themes, management sentiment (positive/neutral/negative) and any forward-looking statements.
Context:\n{context}\n\nQuestion: {question}\nAnswer:''')
        qa = RetrievalQA.from_chain_type(llm=llm, retriever=retriever)
        question = 'Identify recurring themes, management sentiment, and forward-looking statements in these documents.'
        answer = qa.run(question)
        return {'analysis': answer}

    # -------------------- Orchestration: run_forecast_pipeline --------------------
    def run_forecast_pipeline(company: str='TCS', quarters:int=2) -> Dict:
        """Main pipeline that uses the two tools and synthesizes a structured forecast.
        Returns a JSON-serializable dict.
        """
        docs = fetch_financial_documents(company, quarters)
        if not docs:
            raise Exception('No documents found. Place files in ./data or ensure network access for fetcher.')
        metrics = extract_financial_metrics(docs)
        qualitative = qualitative_rag_analysis(docs, top_k=3)
        # Synthesize final JSON using LLM prompt
        llm = OllamaLLM(model=OLLAMA_LLM_MODEL, temperature=0.2)
        synthesis_prompt = f"""You are a financial analyst. Use the metrics: {json.dumps(metrics)} and qualitative analysis: {json.dumps(qualitative)} to create a structured forecast for the next quarter for the company. Provide keys: revenue_trend, margin_trend, management_sentiment, risks, opportunities. Keep answers concise and factual."""
        forecast_text = llm.invoke(synthesis_prompt)
        result = {
            'company': company,
            'quarters_analyzed': quarters,
            'metrics': metrics,
            'qualitative': qualitative,
            'forecast_text': forecast_text
        }
        return result
