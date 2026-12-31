// Tags, download sizes (GB) and licences as published by the Ollama registry, checked 2026-12-31.

export type Size = { tag: string; gb: number; licence?: string }
type Family = {
  id: string
  name: string
  maker: string
  licence: string
  about: string
  sizes: Size[]
}
type ModelType = { id: string; label: string; about: string; families: Family[] }

const sizes = (list: [string, number, string?][]): Size[] =>
  list.map(([tag, gb, licence]) => ({ tag, gb, licence }))

const family = (
  id: string,
  name: string,
  maker: string,
  licence: string,
  about: string,
  list: [string, number, string?][],
): Family => ({ id, name, maker, licence, about, sizes: sizes(list) })

const APACHE = 'Apache 2.0'
const MIT = 'MIT'
const QWEN_RESEARCH = 'Qwen Research (non-commercial)'

export const CATALOG: ModelType[] = [
  {
    id: 'chat',
    label: 'Everyday chat',
    about: 'General assistants for questions, writing and ideas.',
    families: [
      family('qwen3', 'Qwen 3', 'Alibaba', APACHE, 'Strong all-rounder that reasons before answering.', [
        ['0.6b', 0.5], ['1.7b', 1.4], ['4b', 2.5], ['8b', 5.2], ['14b', 9.3], ['30b', 18.6],
      ]),
      family('qwen3.5', 'Qwen 3.5', 'Alibaba', APACHE, 'Newer Qwen with long context.', [
        ['0.8b', 1.3], ['2b', 2.7], ['4b', 3.3], ['9b', 6.6], ['27b', 17.5], ['35b', 22.1],
      ]),
      family('qwen4', 'Qwen 4', 'Alibaba', APACHE, 'Newest Qwen. Needs a large machine.', [
        ['35b-a3b', 37.0],
      ]),
      family('qwen3.8', 'Qwen 3.8', 'Alibaba', APACHE, 'Built for long, multi-step work.', [
        ['27b', 17.7],
      ]),
      family('qwen2.5', 'Qwen 2.5', 'Alibaba', APACHE, 'Very small versions run almost anywhere.', [
        ['0.5b', 0.4], ['1.5b', 1.0], ['3b', 1.9, QWEN_RESEARCH], ['7b', 4.7], ['14b', 9.0],
        ['32b', 19.9],
      ]),
      family('gemma4', 'Gemma 4', 'Google', APACHE, 'Capable family from laptop to workstation.', [
        ['e2b', 4.6], ['e4b', 6.6], ['12b', 8.0], ['26b', 18.7], ['31b', 20.4],
      ]),
      family('gemma3', 'Gemma 3', 'Google', 'Gemma Terms of Use', 'Compact and fluent.', [
        ['270m', 0.3], ['1b', 0.8], ['4b', 3.4], ['12b', 8.2], ['27b', 17.4],
      ]),
      family('llama3.2', 'Llama 3.2', 'Meta', 'Llama 3.2 Community', 'Small, quick Llama.', [
        ['1b', 1.3], ['3b', 2.0],
      ]),
      family('llama3.1', 'Llama 3.1', 'Meta', 'Llama 3.1 Community', 'Widely used general model.', [
        ['8b', 4.9], ['70b', 42.5],
      ]),
      family('llama3.3', 'Llama 3.3', 'Meta', 'Llama 3.3 Community', 'Large Llama for big machines.', [
        ['70b', 42.5],
      ]),
      family('mistral', 'Mistral', 'Mistral AI', APACHE, 'Dependable 7B classic.', [['7b', 4.4]]),
      family('ministral-3', 'Ministral 3', 'Mistral AI', APACHE, 'Made for local hardware.', [
        ['3b', 3.0], ['8b', 6.0], ['14b', 9.1],
      ]),
      family('mistral-nemo', 'Mistral Nemo', 'Mistral AI and NVIDIA', APACHE, 'Long context, 12B.', [
        ['12b', 7.1],
      ]),
      family('mistral-small', 'Mistral Small', 'Mistral AI', APACHE, 'Quality at 24B.', [
        ['24b', 14.3],
      ]),
      family('mixtral', 'Mixtral', 'Mistral AI', APACHE, 'Mixture of experts.', [['8x7b', 26.4]]),
      family('phi4', 'Phi-4', 'Microsoft', MIT, 'Good at logic for its size.', [['14b', 9.1]]),
      family('phi4-mini', 'Phi-4 mini', 'Microsoft', MIT, 'Small and sharp.', [['3.8b', 2.5]]),
      family('gpt-oss', 'gpt-oss', 'OpenAI', APACHE, 'Open-weight reasoning models.', [
        ['20b', 13.8], ['120b', 65.4],
      ]),
      family('granite4.1', 'Granite 4.1', 'IBM', APACHE, 'Business-oriented assistant.', [
        ['3b', 2.1], ['8b', 5.3], ['30b', 17.5],
      ]),
      family('olmo-3', 'OLMo 3', 'Ai2', APACHE, 'Fully open: data and recipe too.', [
        ['7b', 4.5], ['32b', 19.5],
      ]),
      family('muse-glimmer', 'Muse Glimmer', 'Meta', APACHE, 'For long tasks on one GPU.', [
        ['30b', 18.2],
      ]),
    ],
  },
  {
    id: 'small',
    label: 'Small and fast',
    about: 'For older or low-memory computers. Expect more mistakes.',
    families: [
      family('smollm2', 'SmolLM2', 'Hugging Face', APACHE, 'Tiny models that load in seconds.', [
        ['135m', 0.3], ['360m', 0.7], ['1.7b', 1.8],
      ]),
      family('tinyllama', 'TinyLlama', 'TinyLlama project', APACHE, 'A 1B chat model.', [
        ['1.1b', 0.6],
      ]),
      family('granite4', 'Granite 4 nano', 'IBM', APACHE, 'Efficient small models.', [
        ['350m', 0.7], ['1b', 3.3], ['3b', 2.1],
      ]),
      family('falcon3', 'Falcon 3', 'TII', 'TII Falcon License', 'Small general models.', [
        ['1b', 1.8], ['3b', 2.0], ['7b', 4.6], ['10b', 6.3],
      ]),
    ],
  },
  {
    id: 'coding',
    label: 'Coding',
    about: 'Writing and explaining code.',
    families: [
      family('qwen2.5-coder', 'Qwen 2.5 Coder', 'Alibaba', APACHE, 'Coding help at every size.', [
        ['0.5b', 0.4], ['1.5b', 1.0], ['3b', 1.9, QWEN_RESEARCH], ['7b', 4.7], ['14b', 9.0],
        ['32b', 19.9],
      ]),
      family('qwen3-coder', 'Qwen 3 Coder', 'Alibaba', APACHE, 'Large coding model.', [
        ['30b', 18.6],
      ]),
      family('devstral-small-2', 'Devstral Small 2', 'Mistral AI', APACHE, 'Works across files.', [
        ['24b', 15.2],
      ]),
      family('deepseek-coder', 'DeepSeek Coder', 'DeepSeek', 'DeepSeek License', 'Compact coder.', [
        ['1.3b', 0.8], ['6.7b', 3.8],
      ]),
      family('deepseek-coder-v2', 'DeepSeek Coder V2', 'DeepSeek', 'DeepSeek License', 'MoE coder.', [
        ['16b', 8.9],
      ]),
      family('codellama', 'Code Llama', 'Meta', 'Llama 2 Community', 'Older, well known coder.', [
        ['7b', 3.8], ['13b', 7.4], ['34b', 19.1],
      ]),
      family('codegemma', 'CodeGemma', 'Google', 'Gemma Terms of Use', 'Gemma for code.', [
        ['7b', 5.0],
      ]),
    ],
  },
  {
    id: 'reasoning',
    label: 'Reasoning',
    about: 'Think step by step before answering. Slower.',
    families: [
      family('deepseek-r1', 'DeepSeek R1', 'DeepSeek', MIT, 'Shows its thinking.', [
        ['1.5b', 1.1], ['7b', 4.7], ['8b', 5.2], ['14b', 9.0], ['32b', 19.9], ['70b', 42.5],
      ]),
      family('phi4-mini-reasoning', 'Phi-4 mini reasoning', 'Microsoft', MIT, 'Small reasoner.', [
        ['3.8b', 3.2],
      ]),
      family('phi4-reasoning', 'Phi-4 reasoning', 'Microsoft', MIT, 'Maths and logic.', [
        ['14b', 11.1],
      ]),
      family('magistral', 'Magistral', 'Mistral AI', APACHE, 'Reasoning at 24B.', [['24b', 14.3]]),
      family('qwq', 'QwQ', 'Alibaba', APACHE, 'Deep reasoning at 32B.', [['32b', 19.9]]),
    ],
  },
  {
    id: 'vision',
    label: 'Vision (sees images)',
    about: 'These models can look at images you attach to a message.',
    families: [
      family('moondream', 'Moondream', 'Moondream', APACHE, 'Small image model that runs on a CPU.', [
        ['1.8b', 1.7],
      ]),
      family('llava', 'LLaVA', 'LLaVA project', APACHE, 'General image questions. Needs more memory.', [
        ['7b', 4.7], ['13b', 8.0, 'Llama 2 Community'],
      ]),
    ],
  },
  {
    id: 'fewer-refusals',
    label: 'Fewer refusals (community)',
    about:
      'Community fine-tunes that decline less often. They can produce wrong or harmful text, ' +
      'and you are responsible for how you use it.',
    families: [
      family('dolphin3', 'Dolphin 3', 'Cognitive Computations', 'Llama 3.1 Community', 'Newest Dolphin.', [
        ['8b', 4.9],
      ]),
      family('dolphin-mistral', 'Dolphin Mistral', 'Cognitive Computations', APACHE, 'On Mistral 7B.', [
        ['7b', 4.1],
      ]),
      family(
        'dolphin-llama3', 'Dolphin Llama 3', 'Cognitive Computations', 'Llama 3 Community',
        'On Llama 3.', [['8b', 4.7], ['70b', 40.0]],
      ),
      family('dolphin-mixtral', 'Dolphin Mixtral', 'Cognitive Computations', APACHE, 'On Mixtral.', [
        ['8x7b', 26.4],
      ]),
      family(
        'dolphin-phi', 'Dolphin Phi', 'Cognitive Computations',
        'Microsoft Research (non-commercial)', 'Small, on Phi-2.', [['2.7b', 1.6]],
      ),
      family('llama2-uncensored', 'Llama 2 Uncensored', 'G. Sung and J. Hope', 'Llama 2 Community', 'Older model.', [
        ['7b', 3.8], ['70b', 38.9],
      ]),
      family(
        'wizard-vicuna-uncensored', 'Wizard Vicuna Uncensored', 'Community', 'Not stated (Llama 2 base)',
        'Older model.', [['7b', 3.8], ['13b', 7.4], ['30b', 18.4]],
      ),
    ],
  },
]

export const fullName = (familyId: string, tag: string) => `${familyId}:${tag}`
