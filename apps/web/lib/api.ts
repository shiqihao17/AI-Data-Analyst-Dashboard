export type ChartType = "bar" | "line" | "pie" | "scatter" | "table" | "none";

export type ChartSpec = {
  type: ChartType;
  title: string;
  x: string | null;
  y: string | null;
  color: string | null;
};

export type ColumnProfile = {
  name: string;
  dtype: string;
  missing_count: number;
  unique_count: number;
  sample_values: unknown[];
};

export type DatasetProfile = {
  dataset_id: string;
  table_name: string;
  filename: string;
  row_count: number;
  columns: ColumnProfile[];
  preview_rows: Record<string, unknown>[];
};

export type QueryResponse = {
  dataset_id: string;
  question: string;
  generated_sql: string;
  rows: Record<string, unknown>[];
  columns: string[];
  chart: ChartSpec;
  explanation: string;
  assumptions: string[];
  warnings: string[];
  execution_time_ms: number;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api";

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let message = "Request failed.";
    try {
      const body = (await response.json()) as { detail?: string };
      message = body.detail ?? message;
    } catch {
      message = response.statusText;
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export async function uploadDataset(file: File): Promise<DatasetProfile> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${API_BASE_URL}/datasets/upload`, {
    method: "POST",
    body: form
  });
  const payload = await parseResponse<{ dataset: DatasetProfile }>(response);
  return payload.dataset;
}

export async function askQuestion(datasetId: string, question: string): Promise<QueryResponse> {
  const response = await fetch(`${API_BASE_URL}/query`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ dataset_id: datasetId, question })
  });
  return parseResponse<QueryResponse>(response);
}
