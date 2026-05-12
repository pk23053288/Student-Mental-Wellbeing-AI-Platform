export default function RiskBadge({tier}){
  const t = (tier || 'missing').toLowerCase()
  const cls = {
    low:'bg-green-100 text-green-800', moderate:'bg-yellow-100 text-yellow-800',
    high:'bg-orange-100 text-orange-800', critical:'bg-red-100 text-red-800', missing:'bg-gray-100 text-gray-700'
  }[t] || 'bg-gray-100 text-gray-700'
  return <span className={`px-3 py-1 rounded-full text-sm font-semibold ${cls}`}>{t}</span>
}
