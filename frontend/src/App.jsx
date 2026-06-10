import { useState } from "react";
import { ingestPdf, askQuestion } from "./api";
import "./App.css";

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [documentId, setDocumentId] = useState("");
  const [chunksInserted, setChunksInserted] = useState(null);

  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(5);

  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState([]);

  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  const handleFileChange = (event) => {
    const file = event.target.files?.[0];

    setError("");
    setAnswer("");
    setSources([]);
    setChunksInserted(null);

    if (!file) {
      setSelectedFile(null);
      return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are allowed.");
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Please select a PDF file first.");
      return;
    }

    setUploading(true);
    setError("");
    setAnswer("");
    setSources([]);

    try {
      const result = await ingestPdf(selectedFile);

      setDocumentId(result.document_id);
      setChunksInserted(result.chunks_inserted);
    } catch (err) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleAsk = async () => {
    if (!question.trim()) {
      setError("Please enter a question.");
      return;
    }

    setAsking(true);
    setError("");
    setAnswer("");
    setSources([]);

    try {
      const result = await askQuestion({
        question,
        documentId: documentId || null,
        topK,
      });

      setAnswer(result.answer);
      setSources(result.sources || []);
    } catch (err) {
      setError(err.message || "Question failed");
    } finally {
      setAsking(false);
    }
  };

  const handleExampleQuestion = (sampleQuestion) => {
    setQuestion(sampleQuestion);
  };

  return (
    <div className="page">
      <header className="hero">
        <div>
          <p className="eyebrow">Multimodal PDF RAG</p>
          <h1>Ask questions from PDFs with text, OCR, tables and images</h1>
          <p className="subtitle">
            Upload a PDF, ingest it into Qdrant, then ask grounded questions.
            Current limit: 3-page PDFs.
          </p>
        </div>
      </header>

      <main className="layout">
        <section className="card">
          <h2>1. Upload PDF</h2>

          <div className="uploadBox">
            <input
              type="file"
              accept="application/pdf"
              onChange={handleFileChange}
            />

            {selectedFile && (
              <div className="fileInfo">
                <strong>{selectedFile.name}</strong>
                <span>{Math.round(selectedFile.size / 1024)} KB</span>
              </div>
            )}
          </div>

          <button
            className="primaryButton"
            onClick={handleUpload}
            disabled={uploading || !selectedFile}
          >
            {uploading ? "Ingesting PDF..." : "Ingest PDF"}
          </button>

          {documentId && (
            <div className="successBox">
              <p><strong>Document ID:</strong></p>
              <code>{documentId}</code>
              <p><strong>Chunks inserted:</strong> {chunksInserted}</p>
            </div>
          )}

          <div className="note">
            During ingestion, the backend extracts digital text, OCR text,
            tables and visual descriptions, then stores embeddings in Qdrant.
          </div>
        </section>

        <section className="card">
          <h2>2. Ask Question</h2>

          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Example: What is the total amount in this receipt?"
            rows={5}
          />

          <div className="row">
            <label>
              Top K sources
              <input
                type="number"
                min="1"
                max="10"
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
              />
            </label>
          </div>

          <div className="examples">
            <button onClick={() => handleExampleQuestion("What is this document about?")}>
              Summary
            </button>
            <button onClick={() => handleExampleQuestion("What is the total amount?")}>
              Total amount
            </button>
            <button onClick={() => handleExampleQuestion("What are the key details?")}>
              Key details
            </button>
            <button onClick={() => handleExampleQuestion("Explain the image or visual content.")}>
              Visual content
            </button>
          </div>

          <button
            className="primaryButton"
            onClick={handleAsk}
            disabled={asking || !question.trim()}
          >
            {asking ? "Generating answer..." : "Ask"}
          </button>

          {!documentId && (
            <div className="warningBox">
              No document ID selected. The question will search across all
              ingested documents in your Qdrant collection.
            </div>
          )}
        </section>
      </main>

      {error && (
        <section className="errorBox">
          <strong>Error:</strong>
          <pre>{error}</pre>
        </section>
      )}

      {answer && (
        <section className="resultCard">
          <h2>Answer</h2>
          <div className="answerText">{answer}</div>
        </section>
      )}

      {sources.length > 0 && (
        <section className="resultCard">
          <h2>Sources</h2>

          <div className="sourcesList">
            {sources.map((source, index) => (
              <article className="sourceItem" key={`${source.document_id}-${index}`}>
                <div className="sourceHeader">
                  <span>Source {index + 1}</span>
                  <span className="score">
                    Score: {Number(source.score).toFixed(4)}
                  </span>
                </div>

                <div className="sourceMeta">
                  <span>File: {source.file_name}</span>
                  <span>Page: {source.page_number}</span>
                  <span>Type: {source.content_type}</span>
                </div>

                <pre>{source.text}</pre>
              </article>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

export default App;