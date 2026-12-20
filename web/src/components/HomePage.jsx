export default function HomePage({ onPick }) {
  return (
    <section className="home">
      <h1>Knit a winter sweater that's really yours</h1>
      <p className="lead">Every pattern is worked out stitch by stitch for one person, and checked so it can really be knitted.</p>
      <div className="home-cards">
        <button className="home-card blind" onClick={() => onPick('Surprise me')}>
          <span className="emoji" aria-hidden="true">🎁</span>
          <b>Surprise me</b>
          <span>A blind-box quiz about how they live. We pick the sweater, colours and motif, and tell you why.</span>
          <i>Take the quiz →</i>
        </button>
        <button className="home-card" onClick={() => onPick('Customise')}>
          <span className="emoji" aria-hidden="true">🧶</span>
          <b>Customise it</b>
          <span>Choose who it's for, the size or your own measurements, the sweater and the neckline. Then design it.</span>
          <i>Start designing →</i>
        </button>
      </div>
    </section>
  )
}
