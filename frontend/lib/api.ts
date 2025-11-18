import axios from 'axios'

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
})

export const uploadMETAR = async (file: File): Promise<any> => {
  const formData = new FormData()
  formData.append('file', file)
  
  const response = await apiClient.post('/metar/upload', formData)
  return response.data
}

export const uploadTAF = async (file: File): Promise<any> => {
  const formData = new FormData()
  formData.append('file', file)
  
  const response = await apiClient.post('/taf/upload', formData)
  return response.data
}

export const getRiskReport = async (): Promise<any> => {
  const response = await axios.get(`${API_URL}/risk/compute`)
  return response.data
}

