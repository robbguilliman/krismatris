// En rad i fältet längst ned: vad som gäller nu till vänster, knappen till höger.
// skip är ett mindre val bredvid knappen, eller inget.
function MainLine({ status, hint, skip, children }) {
  return (
    <div className="flex items-center justify-between gap-x-6 max-sm:gap-x-3">
      <div className="min-w-0">
        <p className="font-bold wrap-anywhere max-sm:text-sm">{status}</p>
        <p className="line-clamp-2 text-sm text-muted max-sm:hidden">{hint}</p>
      </div>
      <div className="flex shrink-0 items-center gap-x-5 max-sm:max-w-[60%] max-sm:flex-col-reverse max-sm:items-end">
        {skip}
        {children}
      </div>
    </div>
  )
}

export default MainLine
