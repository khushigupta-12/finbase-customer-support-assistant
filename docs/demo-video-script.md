# FinBase AI Customer Support Assistant — 5-minute demo script

**Target runtime:** exactly 5:00. Replace bracketed stage directions with the real app behavior after loading the six approved PDFs and running the evaluation; do not claim a metric until the actual evaluation output has been generated.

| Time | Narration and on-screen action |
|---|---|
| **0:00–0:35** | **Problem.** “Customers need quick answers about financial products, but generic chatbots can misstate rates, fees, or eligibility. FinBase Support is designed to answer from approved product documents and show where each response came from.” Show the title and the six document categories. |
| **0:35–1:15** | **Architecture.** Show the Mermaid diagram in the README. “The React/Vite client sends a question to FastAPI. The backend extracts PDF text, embeds it with all-MiniLM-L6-v2, stores vectors locally in Chroma, retrieves up to four relevant passages, and asks Gemini to answer only from that context. The API—not the model—builds the source cards from chunk metadata.” |
| **1:15–2:05** | **Document preparation and RAG.** Show the backend pipeline and an example source page. “Each page is extracted with PyMuPDF, cleaned without changing financial amounts, and split into 700-character chunks with 100 characters of overlap. Chunks preserve filename, page, category, and section. A distance threshold filters weak matches. If the documents do not answer, the assistant abstains instead of filling the gap with general financial knowledge.” |
| **2:05–2:40** | **Evaluation and trade-offs.** Show `test_questions.json` and the generated Markdown metrics. “The evaluation suite checks 25 factual, numeric, conditional, comparison, paraphrased, and unsupported questions. We track Precision@4, Recall@4, MRR, citation accuracy, and abstention rate. The benchmark must be reviewed against the actual policy PDFs; scores are meaningful only with approved, current source documents. Local Chroma is simple to operate, while conversation history is in-memory and therefore not shared across instances.” |
| **2:40–4:35** | **Live demo: four supported questions and one unsupported question.** Ask one question per category using values and wording verified in the PDFs. Suggested structure: (1) “What fixed-deposit rate applies to [verified tenure]?” (2) “What is the UPI limit for [verified transaction type]?” (3) “What fee applies to [verified credit-card condition]?” (4) “Which KYC document is accepted for [verified purpose]?” Pause for each response and point to the source document, section, and page. Then ask: “Does FinBase offer cryptocurrency trading or a 30-year home loan?” Show that the assistant says the documents do not provide that information and does not invent an offer or cite an irrelevant source. |
| **4:35–5:00** | **Wrap-up.** “FinBase Support combines document-grounded answers, traceable citations, and explicit abstention. Before production, teams should validate policy accuracy, secure document delivery, configure persistent storage and secrets, and review the evaluation against their actual source materials.” End on the chat UI and project name. |

## Recording checklist

- Place the six authorized PDFs at `backend/data/sample_1.pdf` through `sample_6.pdf`.
- Configure a valid Gemini API key and run the evaluation once; show only the real generated scores.
- Confirm demo numbers, conditions, and all four supported questions directly against current PDF passages before recording.
- Keep secrets out of screen recordings and browser dev tools; use a test environment and non-customer data.
- The first request may take longer because it downloads the embedding model and populates an empty vector store.
