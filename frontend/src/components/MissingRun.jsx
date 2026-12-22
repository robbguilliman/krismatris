// Visas i stället för vyn när omgången är borttagen, till exempel när databasen har raderats.
function MissingRun({ forPlayer = false }) {
  return (
    <main className="space-y-3 p-6 text-ink">
      <h1 className="font-mono text-2xl font-bold">Omgången finns inte längre</h1>
      <p className="text-muted">
        {forPlayer ? (
          'Be spelledaren om en ny länk.'
        ) : (
          <a href="#/" className="text-accent underline underline-offset-4 hover:text-white">
            Till startsidan
          </a>
        )}
      </p>
    </main>
  )
}

export default MissingRun
