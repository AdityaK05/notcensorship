import type { Attachment } from './store'

export const MAX_IMAGES = 4
// The server takes 200,000 characters per message; this leaves room for the typed text.
const MAX_TEXT = 90_000
const MAX_SIDE = 1568
export const ACCEPT =
  'image/png,image/jpeg,image/webp,image/gif,image/bmp,text/*,.md,.csv,.json,.xml,.yaml,.yml,' +
  '.toml,.ini,.log,.py,.js,.ts,.tsx,.jsx,.java,.c,.h,.cpp,.cs,.go,.rs,.rb,.php,.sh,.ps1,.sql'

export type Pending = { images: string[]; files: Attachment[] }
export const NOTHING: Pending = { images: [], files: [] }

/** Re-encode as a smaller JPEG: models resize anyway, and this drops location and camera data. */
async function asJpeg(file: File) {
  const bitmap = await createImageBitmap(file)
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(bitmap.width * scale))
  canvas.height = Math.max(1, Math.round(bitmap.height * scale))
  const context = canvas.getContext('2d')!
  context.fillStyle = '#ffffff'
  context.fillRect(0, 0, canvas.width, canvas.height)
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()
  return canvas.toDataURL('image/jpeg', 0.85).split(',')[1]
}

/** Add files to what is already attached; `problem` says what was left out and why. */
export async function attach(current: Pending, added: File[]) {
  const images = [...current.images]
  const files = [...current.files]
  let problem = ''
  for (const file of added) {
    if (file.type.startsWith('image/')) {
      if (images.length >= MAX_IMAGES) problem = `Up to ${MAX_IMAGES} images per message.`
      else {
        try {
          images.push(await asJpeg(file))
        } catch {
          problem = `${file.name} could not be read as an image.`
        }
      }
      continue
    }
    const text = file.size <= MAX_TEXT * 4 ? await file.text() : undefined
    const used = files.reduce((total, f) => total + f.text.length, 0)
    if (text === undefined || used + text.length > MAX_TEXT) {
      problem = `${file.name} is too long. Attached text can be ${MAX_TEXT.toLocaleString()} characters.`
    } else if (text.includes('\u0000')) {
      problem = `${file.name} is not a text file. Attach images or text files.`
    } else files.push({ name: file.name, text })
  }
  return { pending: { images, files }, problem }
}
