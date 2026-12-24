import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { energy, money } from '../formatters.js';

export default function CostBreakdown({ estimate, appliances }) {
  const names = new Map(appliances.map((row) => [row.id, row.name]));
  const rows = (estimate?.items ?? []).map((row) => ({ ...row, name: names.get(row.id) ?? row.id }));
  return <section className="panel chart-panel">
    <h2>Appliance cost breakdown</h2>
    {rows.length === 0 ? <p>Add appliances to see their estimated costs.</p> : <>
      <div aria-hidden="true" className="chart">
        <ResponsiveContainer width="100%" height={Math.max(190, 55 * rows.length)}>
          <BarChart data={rows} layout="vertical" margin={{ left: 4, right: 12 }}>
            <CartesianGrid stroke="#d7e0eb" strokeDasharray="4 4" horizontal={false} />
            <XAxis type="number" tickFormatter={(value) => `Rs. ${value.toLocaleString()}`} />
            <YAxis type="category" dataKey="name" width={95} />
            <Tooltip formatter={(value) => [money(value), 'Estimated cost']} />
            <Bar dataKey="cost" fill="#eab308" radius={[0, 5, 5, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <dl className="list-rows" aria-label="Appliance costs in text">
        {rows.map((row) => <div key={row.id}><dt>{row.name}</dt><dd>{energy(row.units)} · {money(row.cost)}</dd></div>)}
      </dl>
    </>}
  </section>;
}
