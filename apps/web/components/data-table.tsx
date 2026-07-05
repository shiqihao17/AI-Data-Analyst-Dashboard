function formatCell(value: unknown) {
  if (value === null || value === undefined) return "";
  if (typeof value === "number") return Number.isInteger(value) ? value.toString() : value.toLocaleString();
  return String(value);
}

export function DataTable({
  rows,
  columns,
  maxHeight = "max-h-96"
}: {
  rows: Record<string, unknown>[];
  columns: string[];
  maxHeight?: string;
}) {
  if (!rows.length || !columns.length) {
    return <div className="rounded-md border border-dashed p-6 text-sm text-muted-foreground">No rows to display.</div>;
  }

  return (
    <div className={`overflow-auto rounded-md border ${maxHeight}`}>
      <table className="w-full min-w-[640px] border-collapse text-left text-sm">
        <thead className="sticky top-0 bg-muted">
          <tr>
            {columns.map((column) => (
              <th key={column} className="border-b px-3 py-2 font-semibold">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="odd:bg-background even:bg-muted/40">
              {columns.map((column) => (
                <td key={column} className="border-b px-3 py-2 align-top text-muted-foreground">
                  {formatCell(row[column])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
