// Ett sparat svar, ord för ord. actors behövs för namnen på dem som svaret handlar om.
function ReflectionAnswer({ reflection, actors }) {
  const { intent, beliefs, surprise } = reflection
  const answers = [
    ['Vad vi ville uppnå', intent],
    ...beliefs.map(({ actor_id, text }) => [
      `Vad vi trodde att ${actors.find(({ id }) => id === actor_id)?.name} ville`,
      text,
    ]),
    ['Vad som överraskade oss', surprise],
  ]
  return (
    <dl className="space-y-3">
      {answers.map(([question, text]) => (
        <div key={question}>
          <dt className="text-sm text-muted">{question}</dt>
          <dd className="wrap-anywhere">{text || 'Inget svar'}</dd>
        </div>
      ))}
    </dl>
  )
}

export default ReflectionAnswer
