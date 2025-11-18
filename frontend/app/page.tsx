import Link from 'next/link'

export default function Home() {
  return (
    <div className="max-w-7xl mx-auto">
      <div className="bg-white rounded-lg shadow-md p-8">
        <h1 className="text-4xl font-bold text-gray-900 mb-4">
          METAR/TAF Pilot Brief
        </h1>
        <p className="text-lg text-gray-600 mb-8">
          Welcome to your aviation weather analysis dashboard. Upload METAR and TAF files to get comprehensive risk assessments.
        </p>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
          <Link
            href="/dashboard"
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-4 px-6 rounded-lg transition duration-200 text-center"
          >
            Go to Dashboard
          </Link>
          <Link
            href="/metar"
            className="bg-green-600 hover:bg-green-700 text-white font-semibold py-4 px-6 rounded-lg transition duration-200 text-center"
          >
            Upload METAR
          </Link>
          <Link
            href="/taf"
            className="bg-purple-600 hover:bg-purple-700 text-white font-semibold py-4 px-6 rounded-lg transition duration-200 text-center"
          >
            Upload TAF
          </Link>
        </div>
      </div>
    </div>
  )
}

