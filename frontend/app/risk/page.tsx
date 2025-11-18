'use client'

import { useState, useEffect } from 'react'
import RiskResult from './RiskResult'
import LoadingSpinner from '@/components/LoadingSpinner'
import { getRiskReport } from '@/lib/api'

export default function RiskPage() {
  const [riskData, setRiskData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const fetchRiskReport = async () => {
    setLoading(true)
    setError(null)
    
    try {
      const data = await getRiskReport()
      setRiskData(data)
    } catch (err: any) {
      setError(err.message || 'Failed to fetch risk report')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchRiskReport()
  }, [])

  return (
    <div className="max-w-6xl mx-auto">
      <div className="bg-white rounded-lg shadow-md p-8">
        <div className="flex justify-between items-center mb-6">
          <h1 className="text-3xl font-bold text-gray-900">Risk Analysis</h1>
          <button
            onClick={fetchRiskReport}
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded-lg transition duration-200"
          >
            Refresh
          </button>
        </div>
        
        <p className="text-gray-600 mb-8">
          Comprehensive risk assessment based on uploaded METAR and TAF data.
        </p>
        
        {loading && <LoadingSpinner />}
        
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
            {error}
          </div>
        )}
        
        {riskData && <RiskResult data={riskData} />}
      </div>
    </div>
  )
}

