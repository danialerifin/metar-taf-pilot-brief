'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'

export default function Sidebar() {
  const pathname = usePathname()

  const isActive = (path: string) => {
    return pathname === path ? 'bg-blue-50 text-blue-600 border-r-4 border-blue-600' : 'text-gray-700 hover:bg-gray-50'
  }

  return (
    <aside className="w-64 bg-white shadow-lg">
      <div className="p-6">
        <h2 className="text-xl font-bold text-gray-900 mb-6">Navigation</h2>
        <nav className="space-y-2">
          <Link
            href="/dashboard"
            className={`block px-4 py-3 rounded-lg transition duration-200 font-medium ${isActive('/dashboard')}`}
          >
            Dashboard
          </Link>
          <Link
            href="/metar"
            className={`block px-4 py-3 rounded-lg transition duration-200 font-medium ${isActive('/metar')}`}
          >
            METAR Upload
          </Link>
          <Link
            href="/taf"
            className={`block px-4 py-3 rounded-lg transition duration-200 font-medium ${isActive('/taf')}`}
          >
            TAF Upload
          </Link>
          <Link
            href="/risk"
            className={`block px-4 py-3 rounded-lg transition duration-200 font-medium ${isActive('/risk')}`}
          >
            Risk Analysis
          </Link>
        </nav>
      </div>
    </aside>
  )
}

