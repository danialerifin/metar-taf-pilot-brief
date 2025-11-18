'use client'

import ResultCard from '@/components/ResultCard'

interface RiskResultProps {
  data: {
    overall_risk: string
    details: {
      visibility: string
      wind: string
      cloud: string
    }
  }
}

export default function RiskResult({ data }: RiskResultProps) {
  const getRiskColor = (risk: string) => {
    switch (risk.toLowerCase()) {
      case 'green':
        return 'bg-green-500'
      case 'yellow':
        return 'bg-yellow-500'
      case 'red':
        return 'bg-red-500'
      default:
        return 'bg-gray-500'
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

  return (
    <div>
      <div className="mb-8">
        <h2 className="text-2xl font-semibold text-gray-900 mb-4">Overall Risk Assessment</h2>
        <div className={`${getRiskColor(data.overall_risk)} text-white rounded-lg p-6 text-center`}>
          <div className="text-4xl font-bold mb-2">{getRiskText(data.overall_risk)}</div>
          <div className="text-lg opacity-90">Risk Level: {data.overall_risk.toUpperCase()}</div>
        </div>
      </div>

      <div>
        <h2 className="text-2xl font-semibold text-gray-900 mb-4">Detailed Analysis</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <ResultCard
            title="Visibility"
            risk={data.details.visibility}
            description="Visibility conditions assessment"
          />
          <ResultCard
            title="Wind"
            risk={data.details.wind}
            description="Wind conditions and crosswind analysis"
          />
          <ResultCard
            title="Cloud"
            risk={data.details.cloud}
            description="Cloud cover and ceiling analysis"
          />
        </div>
      </div>
    </div>
  )
}

