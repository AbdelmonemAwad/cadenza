/** A file path whose parts stay in their order.
 *
 *  A path is a left-to-right structure, but its parts may be Arabic. Left to
 *  the bidirectional algorithm, a run of Arabic folders with the digits and
 *  punctuation between them is laid out right to left as one piece:
 *  `عمرو دياب/2003 - أكتر واحد/03 - Song.mp3` displays with the year and the
 *  track number moved to other folders, and the plan of a move reads as a
 *  different move.
 *
 *  Each part is isolated here, so nothing in one can reorder another, and the
 *  path always reads from the root on the left. Inside a part the base
 *  direction is left to right as well, the way a file listing shows a name:
 *  `2003 - أكتر واحد` keeps its year first and `أغنية.mp3` its extension
 *  last, while the Arabic words themselves still read right to left. */
export default function PathText({ value }: { value: string }) {
  const parts = value.split('/')
  return (
    <span dir="ltr" style={{ unicodeBidi: 'isolate' }}>
      {parts.map((part, i) => (
        <span key={i}>
          {i > 0 && '/'}
          <span dir="ltr" style={{ unicodeBidi: 'isolate' }}>{part}</span>
        </span>
      ))}
    </span>
  )
}
