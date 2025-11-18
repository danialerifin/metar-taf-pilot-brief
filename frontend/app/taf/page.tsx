'use client'

import { useState } from 'react'
import TafUpload from './TafUpload'

export default function TafPage() {
  const [uploadedData, setUploadedData] = useState<any>(null)

  return (
    <div className="max-w-4xl mx-auto">
      <div className="bg-white rounded-lg shadow-md p-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-6">TAF Upload</h1>
        <p className="text-gray-600 mb-8">
          Upload a TAF forecast file for analysis. The system will parse and process the data.
        </p>
        
        <TafUpload onUploadSuccess={setUploadedData} />
        
        {uploadedData && (
          <div className="mt-8 bg-purple-50 rounded-lg p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Upload Successful</h2>
            <pre className="bg-white rounded p-4 overflow-auto text-sm">
              {JSON.stringify(uploadedData, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  )
}

