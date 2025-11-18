'use client'

import { useState } from 'react'
import FileUpload from '@/components/FileUpload'
import LoadingSpinner from '@/components/LoadingSpinner'
import { uploadTAF } from '@/lib/api'

interface TafUploadProps {
  onUploadSuccess: (data: any) => void
}

export default function TafUpload({ onUploadSuccess }: TafUploadProps) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleFileUpload = async (file: File) => {
    setLoading(true)
    setError(null)
    
    try {
      const data = await uploadTAF(file)
      onUploadSuccess(data)
    } catch (err: any) {
      setError(err.message || 'Failed to upload TAF file')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      {loading && <LoadingSpinner />}
      {error && (
        <div className="mb-4 bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
          {error}
        </div>
      )}
      <FileUpload
        onFileSelect={handleFileUpload}
        accept=".txt,.taf"
        label="Upload TAF File"
        description="Drag and drop a TAF file or click to browse"
      />
    </div>
  )
}

