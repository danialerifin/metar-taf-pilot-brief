'use client'

interface ResultCardProps {
  title: string
  risk: string
  description?: string
}

export default function ResultCard({ title, risk, description }: ResultCardProps) {
  const getRiskColor = (risk: string) => {
    switch (risk.toLowerCase()) {
      case 'green':
        return {
          bg: 'bg-green-50',
          border: 'border-green-500',
          text: 'text-green-700',
          badge: 'bg-green-500'
        }
      case 'yellow':
        return {
          bg: 'bg-yellow-50',
          border: 'border-yellow-500',
          text: 'text-yellow-700',
          badge: 'bg-yellow-500'
        }
      case 'red':
        return {
          bg: 'bg-red-50',
          border: 'border-red-500',
          text: 'text-red-700',
          badge: 'bg-red-500'
        }
      default:
        return {
          bg: 'bg-gray-50',
          border: 'border-gray-500',
          text: 'text-gray-700',
          badge: 'bg-gray-500'
        }
    }
  }

  const getRiskText = (risk: string) => {
    switch (risk.toLowerCase()) {
      case 'green':
        return 'Low Risk'
      case 'yellow':
        return 'Moderate Risk'
      case 'red':
        return 'High Risk'
      default:
        return 'Unknown'
    }
  }

  const colors = getRiskColor(risk)

  return (
    <div className={`${colors.bg} border-2 ${colors.border} rounded-lg p-6`}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-semibold text-gray-900">{title}</h3>
        <span className={`${colors.badge} text-white text-xs font-bold px-3 py-1 rounded-full`}>
          {risk.toUpperCase()}
        </span>
      </div>
      <p className={`${colors.text} font-medium mb-2`}>{getRiskText(risk)}</p>
      {description && (
        <p className="text-sm text-gray-600">{description}</p>
      )}
    </div>
  )
}

