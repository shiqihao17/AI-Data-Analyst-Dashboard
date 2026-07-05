"use client";

import { ChangeEvent, FormEvent, useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, Database, Loader2, Send, Upload } from "lucide-react";

import { ChartAdapter } from "@/components/chart-adapter";
import { DataTable } from "@/components/data-table";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { askQuestion, DatasetProfile, QueryResponse, uploadDataset } from "@/lib/api";

type ToastState = {
  kind: "success" | "error";
  message: string;
} | null;

const examples = [
  "What are the top 10 products by revenue?",
  "Show monthly revenue trend.",
  "Compare average order value by region."
];

function columnsFromRows(rows: Record<string, unknown>[]) {
  return rows.length ? Object.keys(rows[0]) : [];
}

export default function DashboardPage() {
  const [dataset, setDataset] = useState<DatasetProfile | null>(null);
  const [question, setQuestion] = useState(examples[0]);
  const [answer, setAnswer] = useState<QueryResponse | null>(null);
  const [history, setHistory] = useState<QueryResponse[]>([]);
  const [toast, setToast] = useState<ToastState>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isAsking, setIsAsking] = useState(false);

  const previewColumns = useMemo(() => columnsFromRows(dataset?.preview_rows ?? []), [dataset]);

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setToast(null);
    setIsUploading(true);
    try {
      const uploaded = await uploadDataset(file);
      setDataset(uploaded);
      setAnswer(null);
      setHistory([]);
      setToast({ kind: "success", message: `${uploaded.filename} loaded with ${uploaded.row_count.toLocaleString()} rows.` });
    } catch (error) {
      setToast({ kind: "error", message: error instanceof Error ? error.message : "Upload failed." });
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!dataset || !question.trim()) return;
    setToast(null);
    setIsAsking(true);
    try {
      const response = await askQuestion(dataset.dataset_id, question.trim());
      setAnswer(response);
      setHistory((current) => [response, ...current.filter((item) => item.question !== response.question)].slice(0, 8));
      setToast({ kind: "success", message: `Query completed in ${response.execution_time_ms.toFixed(1)} ms.` });
    } catch (error) {
      setToast({ kind: "error", message: error instanceof Error ? error.message : "Query failed." });
    } finally {
      setIsAsking(false);
    }
  }

  return (
    <main className="min-h-screen">
      <div className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Database className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-semibold">AI Data Analyst Dashboard</h1>
              <p className="text-sm text-muted-foreground">CSV analytics powered by validated SQL plans</p>
            </div>
          </div>
          <div className="hidden items-center gap-2 text-sm text-muted-foreground sm:flex">
            <span className="h-2 w-2 rounded-full bg-primary" />
            Mock LLM ready
          </div>
        </div>
      </div>

      <div className="mx-auto grid max-w-7xl gap-5 px-4 py-5 sm:px-6 lg:grid-cols-[380px_1fr] lg:px-8">
        <aside className="space-y-5">
          <Card>
            <CardHeader>
              <CardTitle>Dataset</CardTitle>
              <CardDescription>{dataset ? dataset.filename : "No dataset loaded"}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <label className="flex min-h-36 cursor-pointer flex-col items-center justify-center gap-3 rounded-md border border-dashed bg-muted/40 px-4 text-center transition-colors hover:bg-muted">
                {isUploading ? <Loader2 className="h-6 w-6 animate-spin text-primary" /> : <Upload className="h-6 w-6 text-primary" />}
                <span className="text-sm font-medium">{isUploading ? "Loading CSV" : "Choose CSV file"}</span>
                <Input className="hidden" type="file" accept=".csv,text/csv" onChange={handleUpload} disabled={isUploading} />
              </label>

              {dataset ? (
                <div className="grid grid-cols-2 gap-3 text-sm">
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Rows</div>
                    <div className="text-lg font-semibold">{dataset.row_count.toLocaleString()}</div>
                  </div>
                  <div className="rounded-md border p-3">
                    <div className="text-muted-foreground">Columns</div>
                    <div className="text-lg font-semibold">{dataset.columns.length.toLocaleString()}</div>
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Schema</CardTitle>
              <CardDescription>{dataset ? dataset.table_name : "Waiting for upload"}</CardDescription>
            </CardHeader>
            <CardContent>
              {dataset ? (
                <div className="max-h-[430px] space-y-2 overflow-auto pr-1">
                  {dataset.columns.map((column) => (
                    <div key={column.name} className="rounded-md border p-3">
                      <div className="flex items-center justify-between gap-3">
                        <span className="truncate text-sm font-medium">{column.name}</span>
                        <span className="rounded-sm bg-muted px-2 py-1 text-xs text-muted-foreground">{column.dtype}</span>
                      </div>
                      <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                        <span>Missing {column.missing_count.toLocaleString()}</span>
                        <span>Unique {column.unique_count.toLocaleString()}</span>
                      </div>
                      <div className="mt-2 truncate text-xs text-muted-foreground">
                        {column.sample_values.map(String).join(", ")}
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-md border border-dashed p-6 text-sm text-muted-foreground">Schema appears after upload.</div>
              )}
            </CardContent>
          </Card>
        </aside>

        <section className="space-y-5">
          {toast ? (
            <div
              className={`flex items-center gap-2 rounded-md border px-4 py-3 text-sm ${
                toast.kind === "success" ? "border-primary/30 bg-primary/10" : "border-destructive/30 bg-destructive/10"
              }`}
            >
              {toast.kind === "success" ? <CheckCircle2 className="h-4 w-4 text-primary" /> : <AlertTriangle className="h-4 w-4 text-destructive" />}
              <span>{toast.message}</span>
            </div>
          ) : null}

          <Card>
            <CardHeader>
              <CardTitle>Ask</CardTitle>
              <CardDescription>{dataset ? "The analyst will generate SQL against the active table." : "Upload a CSV first."}</CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-3" onSubmit={handleAsk}>
                <Textarea
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  disabled={!dataset || isAsking}
                  placeholder="Ask a business question..."
                />
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap gap-2">
                    {examples.map((example) => (
                      <Button key={example} type="button" variant="outline" size="sm" onClick={() => setQuestion(example)} disabled={isAsking}>
                        {example}
                      </Button>
                    ))}
                  </div>
                  <Button type="submit" disabled={!dataset || isAsking || !question.trim()}>
                    {isAsking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                    Run
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          {answer ? (
            <>
              <Card>
                <CardHeader>
                  <CardTitle>{answer.chart.title}</CardTitle>
                  <CardDescription>{answer.explanation}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <ChartAdapter spec={answer.chart} rows={answer.rows} />
                  {answer.warnings.length || answer.assumptions.length ? (
                    <div className="grid gap-3 md:grid-cols-2">
                      {answer.assumptions.length ? (
                        <div className="rounded-md border bg-muted/30 p-3 text-sm">
                          <div className="mb-2 font-medium">Assumptions</div>
                          <ul className="space-y-1 text-muted-foreground">
                            {answer.assumptions.map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                      {answer.warnings.length ? (
                        <div className="rounded-md border border-secondary/60 bg-secondary/15 p-3 text-sm">
                          <div className="mb-2 font-medium">Warnings</div>
                          <ul className="space-y-1 text-muted-foreground">
                            {answer.warnings.map((item) => (
                              <li key={item}>{item}</li>
                            ))}
                          </ul>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Generated SQL</CardTitle>
                  <CardDescription>{answer.execution_time_ms.toFixed(1)} ms execution time</CardDescription>
                </CardHeader>
                <CardContent>
                  <pre className="overflow-auto rounded-md bg-[#172026] p-4 text-sm text-white">
                    <code>{answer.generated_sql}</code>
                  </pre>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle>Results</CardTitle>
                  <CardDescription>{answer.rows.length.toLocaleString()} rows returned</CardDescription>
                </CardHeader>
                <CardContent>
                  <DataTable rows={answer.rows} columns={answer.columns} />
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardHeader>
                <CardTitle>Preview</CardTitle>
                <CardDescription>{dataset ? "First 100 rows" : "Sample rows appear here"}</CardDescription>
              </CardHeader>
              <CardContent>
                {dataset ? (
                  <DataTable rows={dataset.preview_rows} columns={previewColumns} />
                ) : (
                  <div className="rounded-md border border-dashed p-10 text-center text-sm text-muted-foreground">
                    Upload `sample-data/ecommerce_orders.csv` to start.
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {history.length ? (
            <Card>
              <CardHeader>
                <CardTitle>Query History</CardTitle>
                <CardDescription>{history.length} recent analyses</CardDescription>
              </CardHeader>
              <CardContent className="space-y-2">
                {history.map((item) => (
                  <button
                    key={`${item.question}-${item.execution_time_ms}`}
                    className="w-full rounded-md border p-3 text-left text-sm transition-colors hover:bg-muted"
                    onClick={() => {
                      setAnswer(item);
                      setQuestion(item.question);
                    }}
                  >
                    <div className="font-medium">{item.question}</div>
                    <div className="mt-1 text-xs text-muted-foreground">
                      {item.chart.type} chart · {item.rows.length} rows · {item.execution_time_ms.toFixed(1)} ms
                    </div>
                  </button>
                ))}
              </CardContent>
            </Card>
          ) : null}
        </section>
      </div>
    </main>
  );
}
