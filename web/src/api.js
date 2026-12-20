// Every call to the Heather Season backend goes through this file.
// The request and response shapes are in docs/contract.md.

const BASE_URL = import.meta.env.VITE_API_URL

async function call(method, path, body) {
  if (!BASE_URL) throw new Error('VITE_API_URL is not set. Copy .env.example to .env.local and add the ApiUrl.')
  const response = await fetch(BASE_URL + path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error || `Something went wrong on our side (${response.status}).`)
  return data
}

export const getOptions = () => call('GET', '/options')
export const makeDesign = (request) => call('POST', '/design', request)
export const saveDesign = (request) => call('POST', '/designs', request)
export const loadDesign = (id) => call('GET', `/designs/${encodeURIComponent(id)}`)
export const aiMotif = (answers, level, style) => call('POST', '/ai-motif', { answers, level, style })
export const aiPhoto = (image, style, colours, details = {}) => call('POST', '/photo', { image, style, colours, ...details })
export const calculate = (tool, body) => call('POST', `/calc/${tool}`, body)
export const getQuiz = () => call('GET', '/quiz')
export const buildQuiz = (answers) => call('POST', '/quiz', answers)
export const motifPicture = (subject, seed = 0) => call('POST', '/motif-picture', { subject, seed })
