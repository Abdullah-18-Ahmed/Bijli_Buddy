export function Feedback({ error, retry }) {
  if (!error) return null;
  return <div className="feedback" role="alert">
    <p>{error.message}</p>
    {error.fields?.length > 0 && <ul>{error.fields.map((field, index) =>
      <li key={`${field.path}-${index}`}>{field.path ? `${field.path.replaceAll('_', ' ')} · ` : ''}{field.message}</li>)}</ul>}
    {retry && <button className="button secondary" type="button" onClick={retry}>Retry</button>}
  </div>;
}

export function Loading({ label = 'Loading household data…' }) {
  return <div className="panel skeleton" role="status">{label}</div>;
}

export function PageHeading({ title, subtitle }) {
  return <header className="page-heading"><h1 tabIndex={-1}>{title}</h1>{subtitle && <p>{subtitle}</p>}</header>;
}
