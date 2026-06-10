const API_BASE_URL = "/api";

export async function ingestPdf(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/ingest`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(errorText || "PDF ingestion failed");
  }

  return response.json();
}

export async function askQuestion({ question, documentId, topK = 5 }) {
  const formData = new FormData();
  formData.append("question", question);
  formData.append("top_k", String(topK));

  if (documentId) {
    formData.append("document_id", documentId);
  }

  const response = await fetch(`${API_BASE_URL}/ask`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(errorText || "Question answering failed");
  }

  return response.json();
}