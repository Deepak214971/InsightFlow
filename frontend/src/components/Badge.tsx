interface Props {
  kind?: 'action' | 'decision' | 'risk' | 'dependency' | 'question'
  text?: string
  tone?: 'green' | 'yellow' | 'red'
}

export default function Badge({ kind, text, tone }: Props) {
  let className = 'badge'
  let label = text ?? ''
  if (tone) {
    className += ` ${tone}`
  } else if (kind) {
    className += ` ${kind}`
    label = label || kind
  }
  return <span className={className}>{label}</span>
}
