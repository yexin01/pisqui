/**
 * API service for communicating with the PISQUI backend.
 * Handles document uploads, analysis execution, and report retrieval.
 */

const API_BASE = '/api';

/**
 * Fetch all available analysis types.
 */
export async function getAnalysisTypes() {
  const response = await fetch(`${API_BASE}/analysis-types`);
  if (!response.ok) {
    throw new Error('Failed to fetch analysis types');
  }
  return response.json();
}

/**
 * Upload a PDF document for processing.
 * @param {File} file - The PDF file to upload
 * @param {string} analysisType - The type of analysis to perform
 */
export async function uploadDocument(file, analysisType) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('analysis_type', analysisType);

  const response = await fetch(`${API_BASE}/documents/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Upload failed');
  }

  return response.json();
}

/**
 * Submit text content for processing.
 * @param {string} content - The text content to process
 * @param {string} analysisType - The type of analysis to perform
 */
export async function submitText(content, analysisType) {
  const formData = new FormData();
  formData.append('content', content);
  formData.append('analysis_type', analysisType);

  const response = await fetch(`${API_BASE}/documents/text`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Submission failed');
  }

  return response.json();
}

/**
 * Get a document by ID.
 * @param {string} documentId - The document ID
 */
export async function getDocument(documentId) {
  const response = await fetch(`${API_BASE}/documents/${documentId}`);
  
  if (!response.ok) {
    if (response.status === 404) {
      throw new Error('Document not found');
    }
    throw new Error('Failed to fetch document');
  }
  
  return response.json();
}

/**
 * Run analysis on extracted document data.
 * @param {string} analysisType - The type of analysis to run
 * @param {object} inputs - The input data (extracted or form data)
 * @param {string} documentId - Optional document ID reference
 */
export async function runAnalysis(analysisType, inputs, documentId = null) {
  const response = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      analysis_type: analysisType,
      inputs: inputs,
      document_id: documentId,
    }),
  });
  
  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.detail || 'Analysis failed');
  }
  
  return response.json();
}

/**
 * Get a completed report by ID.
 * @param {string} analysisId - The analysis ID
 */
export async function getReport(analysisId) {
  const response = await fetch(`${API_BASE}/reports/${analysisId}`);
  
  if (!response.ok) {
    if (response.status === 404) {
      throw new Error('Report not found');
    }
    throw new Error('Failed to fetch report');
  }
  
  return response.json();
}

/**
 * Download report as PDF.
 * @param {string} analysisId - The analysis ID
 */
export async function downloadPdf(analysisId) {
  const response = await fetch(`${API_BASE}/reports/${analysisId}/pdf`);
  
  if (!response.ok) {
    throw new Error('Failed to generate PDF');
  }
  
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `analysis-${analysisId}.pdf`;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}

/**
 * Send a message to the assistant.
 * @param {string} analysisId - The analysis ID for context
 * @param {string} question - The user's question
 */
export async function sendAssistantMessage(analysisId, question) {
  const response = await fetch(`${API_BASE}/assistant/message`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      analysis_id: analysisId,
      question: question,
    }),
  });
  
  if (!response.ok) {
    throw new Error('Failed to get assistant response');
  }
  
  return response.json();
}

/**
 * Get list of recent analyses.
 */
export async function getAnalyses() {
  const response = await fetch(`${API_BASE}/analyses`);
  if (!response.ok) {
    throw new Error('Failed to fetch analyses');
  }
  return response.json();
}

/**
 * Get analysis status (for polling during processing).
 * @param {string} analysisId - The analysis ID
 */
export async function getAnalysisStatus(analysisId) {
  const response = await fetch(`/analysis/${analysisId}`);
  if (!response.ok) {
    if (response.status === 404) {
      throw new Error('Analysis not found');
    }
    throw new Error('Failed to check analysis status');
  }
  return response.json();
}

/**
 * Delete a single analysis.
 * @param {string} analysisId - The analysis ID to delete
 */
export async function deleteAnalysis(analysisId) {
  const response = await fetch(`${API_BASE}/analyses/${analysisId}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    if (response.status === 404) {
      throw new Error('Analysis not found');
    }
    throw new Error('Failed to delete analysis');
  }
  return response.json();
}

/**
 * Clear all completed and failed analyses.
 * WARNING: This is destructive and irreversible.
 */
export async function clearAllAnalyses() {
  const response = await fetch(`${API_BASE}/analyses?confirm=true`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new Error('Failed to clear analyses');
  }
  return response.json();
}
