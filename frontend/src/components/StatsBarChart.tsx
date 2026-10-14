export interface StatsEntry {
  label: string
  value: number
}

interface StatsBarChartProps {
  title: string
  entries: StatsEntry[]
}

export function StatsBarChart({ title, entries }: StatsBarChartProps) {
  const max = entries.reduce((acc, entry) => Math.max(acc, entry.value), 0)

  return (
    <section className="stats-chart">
      <h3 className="stats-chart-title">{title}</h3>
      {entries.length === 0 ? (
        <p className="stats-chart-empty">Sin datos</p>
      ) : (
        <ul className="stats-bars">
          {entries.map((entry) => (
            <li key={entry.label} className="stats-bar-row">
              <span className="stats-bar-label">{entry.label}</span>
              <span className="stats-bar-track">
                <span
                  className="stats-bar-fill"
                  style={{
                    width: `${max > 0 ? (entry.value / max) * 100 : 0}%`,
                  }}
                />
              </span>
              <span className="stats-bar-value">{entry.value}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
