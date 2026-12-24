export default function AgentActivity({ trace }) {
  if (!trace?.length) return null;
  return <details className="activity"><summary>Tool activity</summary>
    <ul>{trace.map((item) => <li key={item.tool}><code dir="ltr">{item.tool}</code> · {item.outcome}</li>)}</ul>
  </details>;
}
