/**
 * Kisan, the guide.
 *
 * A small farmer who walks along the journey track and reacts to what the
 * certifier says. The expressions are not decoration: they encode the four
 * outcomes a reader must tell apart, which the wording alone struggles to do
 * for a young or non-expert reader.
 *
 *   happy    a deep cut is certified
 *   okay     a small cut is certified
 *   sad      nothing can be certified
 *   unsure   the method abstains - it does not know, and says so
 *
 * The "unsure" face matters most. A tool that always answers teaches people to
 * trust it blindly; a shrug is honest, and a face makes that honesty readable
 * at a glance.
 */
export type Mood = "idle" | "walking" | "thinking" | "happy" | "okay" | "sad" | "unsure";

export function Mascot({
  mood = "idle",
  size = 96,
  flip = false,
}: {
  mood?: Mood;
  size?: number;
  flip?: boolean;
}) {
  const walking = mood === "walking";
  const cheering = mood === "happy";

  return (
    <svg
      width={size}
      height={size * 1.25}
      viewBox="0 0 64 80"
      className={`mascot ${walking ? "is-walking" : ""} ${cheering ? "is-cheering" : ""}`}
      style={{ transform: flip ? "scaleX(-1)" : undefined }}
      role="img"
      aria-label={`Kisan the guide looks ${mood}`}
    >
      {/* shadow */}
      <ellipse cx="32" cy="76" rx="15" ry="3" fill="rgba(0,0,0,0.13)" />

      <g className="mascot-body">
        {/* legs */}
        <g className="leg leg-back">
          <rect x="27" y="56" width="6" height="17" rx="3" fill="#5a4632" />
          <rect x="25.5" y="70" width="9" height="5" rx="2.5" fill="#3d3024" />
        </g>
        <g className="leg leg-front">
          <rect x="33" y="56" width="6" height="17" rx="3" fill="#6b5340" />
          <rect x="31.5" y="70" width="9" height="5" rx="2.5" fill="#4a3a2b" />
        </g>

        {/* body */}
        <path
          d="M20 38 Q20 30 32 30 Q44 30 44 38 L46 58 Q46 61 43 61 L21 61 Q18 61 18 58 Z"
          fill="#2e9e5b"
        />
        <path d="M27 31 L32 40 L37 31 Z" fill="#ffffff" opacity="0.85" />

        {/* arms */}
        <g className="arm arm-back">
          <rect x="14" y="38" width="6" height="18" rx="3" fill="#2a8e52" />
          <circle cx="17" cy="57" r="3.6" fill="#e8b88a" />
        </g>
        <g className="arm arm-front">
          <rect x="44" y="38" width="6" height="18" rx="3" fill="#35ad66" />
          <circle cx="47" cy="57" r="3.6" fill="#f0c396" />
        </g>

        {/* head */}
        <circle cx="32" cy="22" r="13" fill="#f0c396" />
        {/* ears */}
        <circle cx="19.5" cy="23" r="2.6" fill="#e8b88a" />
        <circle cx="44.5" cy="23" r="2.6" fill="#e8b88a" />

        <Face mood={mood} />

        {/* conical straw hat */}
        <path d="M32 2 L52 19 Q32 24 12 19 Z" fill="#e8c268" />
        <path d="M32 2 L52 19 Q42 21 32 21 Z" fill="#f2d487" />
        <ellipse cx="32" cy="19.5" rx="20" ry="3.2" fill="#d9ae4f" />
      </g>
    </svg>
  );
}

function Face({ mood }: { mood: Mood }) {
  const blush = (
    <>
      <ellipse cx="23" cy="27" rx="3" ry="1.8" fill="#f09f82" opacity="0.6" />
      <ellipse cx="41" cy="27" rx="3" ry="1.8" fill="#f09f82" opacity="0.6" />
    </>
  );

  if (mood === "happy") {
    return (
      <g>
        {/* closed happy arcs */}
        <path d="M23 22 Q26 18.5 29 22" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
        <path d="M35 22 Q38 18.5 41 22" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
        <path d="M26 27 Q32 33 38 27" stroke="#3d3024" strokeWidth="2.2" fill="none" strokeLinecap="round" />
        {blush}
      </g>
    );
  }

  if (mood === "sad") {
    return (
      <g>
        <circle cx="26.5" cy="23" r="2.1" fill="#3d3024" />
        <circle cx="37.5" cy="23" r="2.1" fill="#3d3024" />
        <path d="M22 19 Q26 17.5 30 19.5" stroke="#3d3024" strokeWidth="1.6" fill="none" strokeLinecap="round" />
        <path d="M42 19 Q38 17.5 34 19.5" stroke="#3d3024" strokeWidth="1.6" fill="none" strokeLinecap="round" />
        <path d="M27 30 Q32 26.5 37 30" stroke="#3d3024" strokeWidth="2.1" fill="none" strokeLinecap="round" />
      </g>
    );
  }

  if (mood === "unsure") {
    return (
      <g>
        {/* one wide eye, one squint: the classic "I really don't know" face */}
        <circle cx="26.5" cy="23" r="2.6" fill="#3d3024" />
        <path d="M35 23.5 Q37.5 21.5 40 23.5" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
        <path d="M27 29 Q30 27.5 32 29 Q34 30.5 37 29" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
      </g>
    );
  }

  if (mood === "thinking") {
    return (
      <g>
        <path d="M24 23 Q26.5 21.5 29 23" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
        <path d="M35 23 Q37.5 21.5 40 23" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
        <path d="M28 29.5 L36 29.5" stroke="#3d3024" strokeWidth="2" strokeLinecap="round" />
        <g className="think-dots">
          <circle cx="47" cy="10" r="1.8" fill="#3d3024" opacity="0.75" />
          <circle cx="52" cy="7" r="2.4" fill="#3d3024" opacity="0.6" />
        </g>
      </g>
    );
  }

  if (mood === "okay") {
    return (
      <g>
        <circle cx="26.5" cy="23" r="2.2" fill="#3d3024" />
        <circle cx="37.5" cy="23" r="2.2" fill="#3d3024" />
        <path d="M27 28.5 Q32 31.5 37 28.5" stroke="#3d3024" strokeWidth="2.1" fill="none" strokeLinecap="round" />
        {blush}
      </g>
    );
  }

  // idle / walking
  return (
    <g>
      <circle cx="26.5" cy="23" r="2.2" fill="#3d3024" className="blink" />
      <circle cx="37.5" cy="23" r="2.2" fill="#3d3024" className="blink" />
      <path d="M28 28.5 Q32 31 36 28.5" stroke="#3d3024" strokeWidth="2" fill="none" strokeLinecap="round" />
    </g>
  );
}
