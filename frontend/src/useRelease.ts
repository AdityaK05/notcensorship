import { useCallback, useEffect, useState } from 'react'
import { api, ApiError, type Release } from './api'

const DAY = 24 * 60 * 60 * 1000

/** Asks GitHub for a newer version once a day, but only if the user turned that on. */
export function useRelease(automatic: boolean) {
  const [release, setRelease] = useState<Release>()
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')

  const check = useCallback(async () => {
    setChecking(true)
    setError('')
    try {
      setRelease(await api.release())
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Something went wrong.')
    } finally {
      setChecking(false)
    }
  }, [])

  useEffect(() => {
    if (!automatic) return
    void check()
    const timer = window.setInterval(check, DAY)
    return () => window.clearInterval(timer)
  }, [automatic, check])

  return { release, checking, error, check }
}
