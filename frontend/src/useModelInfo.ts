import { useEffect, useState } from 'react'
import { api, ApiError, type ModelInfo } from './api'

/** What the installed model in use can do; pass an empty name when there is none. */
export function useModelInfo(model: string) {
  const [found, setFound] = useState<{ model: string; info?: ModelInfo; error?: string }>()

  useEffect(() => {
    if (!model) return
    let current = true
    api.info(model).then(
      (info) => current && setFound({ model, info }),
      (caught) =>
        current &&
        setFound({
          model,
          error: caught instanceof ApiError ? caught.message : 'Something went wrong.',
        }),
    )
    return () => {
      current = false
    }
  }, [model])

  return found && found.model === model ? found : { model, info: undefined, error: undefined }
}
