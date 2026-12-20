// The blind-box quiz on the website side: wording and the request body. The scoring lives in the backend.

export function fillPronouns(text, pronouns) {
  return text.replace(/\{(they|their|them|Their)\}/g, (_, word) => pronouns[word])
}

export function pronounsFor(quiz, forWhom, fit) {
  return quiz.pronouns[forWhom === 'me' ? 'me' : fit]
}

// Only the obsessions that were ticked, and only the follow-ups that were filled in.
export function cleanObsessions(picked, details) {
  return Object.fromEntries(picked.map((key) => [key, Object.fromEntries(
    Object.entries(details[key] ?? {}).filter(([, value]) => String(value).trim() !== ''),
  )]))
}

export function quizBody(state, seed) {
  const body = {
    for: state.forWhom,
    fit: state.fit,
    skill: state.skill,
    answers: state.answers,
    obsessions: cleanObsessions(state.picked, state.details),
    note: state.note.trim(),
    size: state.size,
    seed,
  }
  if (state.fit === 'unisex') body.set = state.set
  if (state.set === 'men' || state.fit === 'men') body.build = state.build
  return body
}

export function questionSet(state) {
  return state.fit === 'unisex' ? state.set : state.fit
}
