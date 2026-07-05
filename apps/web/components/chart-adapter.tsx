import type { ChartSpec } from "@/lib/api";

const palette = ["#2c7a73", "#f2b705", "#e84f74", "#3772ff", "#5b8c5a", "#7b61ff"];

function numeric(value: unknown) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function label(value: unknown) {
  return value === null || value === undefined ? "" : String(value);
}

export function ChartAdapter({ spec, rows }: { spec: ChartSpec; rows: Record<string, unknown>[] }) {
  if (spec.type === "none" || spec.type === "table" || !spec.x || !spec.y || !rows.length) {
    return <div className="rounded-md border border-dashed p-6 text-sm text-muted-foreground">No chart for this result.</div>;
  }

  const data = rows.slice(0, 30).map((row) => ({
    x: label(row[spec.x as string]),
    y: numeric(row[spec.y as string])
  }));
  const maxY = Math.max(...data.map((point) => Math.abs(point.y)), 1);

  if (spec.type === "line" || spec.type === "scatter") {
    const width = 760;
    const height = 280;
    const padding = 42;
    const step = data.length > 1 ? (width - padding * 2) / (data.length - 1) : 0;
    const points = data.map((point, index) => {
      const x = padding + index * step;
      const y = height - padding - (Math.max(point.y, 0) / maxY) * (height - padding * 2);
      return { ...point, sx: x, sy: y };
    });
    const path = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.sx} ${point.sy}`).join(" ");

    return (
      <div className="overflow-x-auto rounded-md border bg-white p-4">
        <svg width={width} height={height} role="img" aria-label={spec.title}>
          <path d={`M ${padding} ${height - padding} H ${width - padding}`} stroke="#cbd5df" />
          <path d={`M ${padding} ${padding} V ${height - padding}`} stroke="#cbd5df" />
          {spec.type === "line" ? <path d={path} fill="none" stroke={palette[0]} strokeWidth="3" /> : null}
          {points.map((point, index) => (
            <g key={`${point.x}-${index}`}>
              <circle cx={point.sx} cy={point.sy} r="4" fill={palette[index % palette.length]} />
              <title>{`${point.x}: ${point.y.toLocaleString()}`}</title>
            </g>
          ))}
        </svg>
      </div>
    );
  }

  if (spec.type === "pie") {
    const total = data.reduce((sum, point) => sum + Math.max(point.y, 0), 0) || 1;
    let cumulative = 0;
    return (
      <div className="rounded-md border bg-white p-4">
        <div className="grid gap-3 md:grid-cols-[220px_1fr]">
          <div
            className="h-52 w-52 rounded-full"
            style={{
              background: `conic-gradient(${data
                .map((point, index) => {
                  const start = cumulative;
                  cumulative += (Math.max(point.y, 0) / total) * 100;
                  return `${palette[index % palette.length]} ${start}% ${cumulative}%`;
                })
                .join(", ")})`
            }}
          />
          <div className="space-y-2 text-sm">
            {data.slice(0, 12).map((point, index) => (
              <div key={`${point.x}-${index}`} className="flex items-center justify-between gap-3">
                <span className="flex min-w-0 items-center gap-2">
                  <span className="h-3 w-3 shrink-0 rounded-sm" style={{ background: palette[index % palette.length] }} />
                  <span className="truncate">{point.x}</span>
                </span>
                <span className="font-medium">{point.y.toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-md border bg-white p-4">
      <div className="flex h-72 min-w-[640px] items-end gap-3">
        {data.map((point, index) => {
          const height = Math.max((Math.max(point.y, 0) / maxY) * 220, 4);
          return (
            <div key={`${point.x}-${index}`} className="flex flex-1 flex-col items-center gap-2">
              <div className="text-xs font-medium text-muted-foreground">{point.y.toLocaleString()}</div>
              <div
                className="w-full rounded-t-sm"
                style={{ height, background: palette[index % palette.length] }}
                title={`${point.x}: ${point.y.toLocaleString()}`}
              />
              <div className="h-10 w-full overflow-hidden text-ellipsis text-center text-xs text-muted-foreground">{point.x}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
