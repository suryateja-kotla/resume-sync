import { useRef, useState } from 'react'
import { FileUp, Loader2 } from 'lucide-react'
import api from '../../api/axios'

const ACCEPT = '.pdf,.docx'

/** Reads the filename the server chose, falling back to a generic one. */
function filenameFrom(disposition: string | undefined): string {
  const match = disposition?.match(/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i)
  return match ? decodeURIComponent(match[1]) : 'Converted_Resume.docx'
}

/** Error bodies arrive as a Blob because the request asks for a file. */
async function errorMessage(err: any): Promise<string> {
  const data = err?.response?.data
  if (data instanceof Blob) {
    try {
      return JSON.parse(await data.text())?.detail ?? 'Could not process this resume.'
    } catch {
      return 'Could not process this resume.'
    }
  }
  return err?.message ?? 'Could not process this resume.'
}

/**
 * HR: pick any candidate resume (PDF or DOCX); it is processed into the org
 * template and the converted .docx downloads straight to this machine.
 * Nothing is stored — the person is not an employee.
 */
export default function ConvertResumeButton() {
  const inputRef = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleFile(file: File) {
    setBusy(true)
    setError(null)
    try {
      const form = new FormData()
      form.append('file', file)
      const res = await api.post('/hr/convert-resume', form, {
        responseType: 'blob',
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 180_000, // extraction is an LLM call and can take a while
      })
      const url = URL.createObjectURL(res.data)
      const link = document.createElement('a')
      link.href = url
      link.download = filenameFrom(res.headers['content-disposition'])
      document.body.appendChild(link)
      link.click()
      link.remove()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(await errorMessage(err))
    } finally {
      setBusy(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  return (
    <div className="flex items-center gap-2">
      {error && (
        <span className="max-w-xs truncate text-xs text-rose-600" title={error}>
          {error}
        </span>
      )}
      <input
        ref={inputRef}
        type="file"
        accept={ACCEPT}
        className="hidden"
        onChange={e => {
          const file = e.target.files?.[0]
          if (file) void handleFile(file)
        }}
      />
      <button
        type="button"
        disabled={busy}
        onClick={() => inputRef.current?.click()}
        title="Upload any resume (PDF or DOCX) and download it in the company template"
        className="inline-flex items-center gap-1.5 rounded-xl border border-violet-200 bg-violet-50 px-3 py-1.5 text-xs font-semibold text-violet-700 transition hover:bg-violet-100 disabled:cursor-wait disabled:opacity-60"
      >
        {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileUp className="h-3.5 w-3.5" />}
        {busy ? 'Processing…' : 'Convert resume'}
      </button>
    </div>
  )
}
