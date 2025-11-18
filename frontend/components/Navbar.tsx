'use client'

import Link from 'next/link'

export default function Navbar() {
  return (
    <nav className="bg-white shadow-md border-b border-gray-200">
      <div className="px-6 py-4">
        <div className="flex items-center justify-between">
          <Link href="/" className="text-2xl font-bold text-blue-600 hover:text-blue-700">
            METAR/TAF Pilot Brief
          </Link>
          <div className="flex items-center space-x-4">
            <Link
              href="/dashboard"
              className="text-gray-700 hover:text-blue-600 font-medium transition duration-200"
            >
              Dashboard
            </Link>
            <Link
              href="/metar"
              className="text-gray-700 hover:text-blue-600 font-medium transition duration-200"
            >
              METAR
            </Link>
            <Link
              href="/taf"
              className="text-gray-700 hover:text-blue-600 font-medium transition duration-200"
            >
              TAF
            </Link>
            <Link
              href="/risk"
              className="text-gray-700 hover:text-blue-600 font-medium transition duration-200"
            >
              Risk
            </Link>
          </div>
        </div>
      </div>
    </nav>
  )
}

