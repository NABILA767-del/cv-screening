function HumanReview({ screeningId }) {
  const [review, setReview] = useState(null);
  const [reviewer, setReviewer] = useState("");
  const [comment, setComment] = useState("");
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setStatus("loading");
    setError("");
    setReview(null);
    setReviewer("");
    setComment("");
    getScreeningReview(screeningId).then((data) => {
      if (active) { setReview(data.review); setStatus("ready"); }
    }).catch((e) => {
      if (active) { setError(errorMessage(e)); setStatus("error"); }
    });
    return () => { active = false; };
  }, [screeningId]);

  async function submit(verdict) {
    if (!reviewer.trim() || !comment.trim()) {
      setError("Indiquez votre référence et justifiez votre avis.");
      return;
    }
    setStatus("saving");
    setError("");
    try {
      const saved = await submitScreeningReview(screeningId, { verdict, reviewer, comment });
      setReview(saved);
      setStatus("ready");
    } catch (e) {
      setError(errorMessage(e));
      setStatus("ready");
    }
  }

  return (
    <section className="review-panel">
      <h3>Validation humaine</h3>
      {status === "loading" && <p>Chargement de l’avis…</p>}
      {error && <p role="alert" className="review-error">{error}</p>}
      {review && (
        <div className="review-record">
          <b>{review.verdict === "preselectionne" ? "Présélection validée" : "Non retenu après revue"}</b>
          <p>{review.comment}</p>
          <small>Référence : {review.reviewer} · {review.reviewed_at}</small>
          <p className="muted">Le score et la recommandation automatique restent inchangés.</p>
        </div>
      )}
      {!review && ["ready", "saving"].includes(status) && (
        <>
          <p>Vérifiez le CV original et les critères de l'offre avant de rendre votre avis.</p>
          <label>Référence du relecteur
            <input maxLength={100} value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
          </label>
          <label>Justification
            <textarea maxLength={1000} rows={3} value={comment} onChange={(e) => setComment(e.target.value)} />
          </label>
          <div className="review-actions">
            <button className="review-accept" disabled={status !== "ready" || !reviewer.trim() || !comment.trim()} onClick={() => submit("preselectionne")}>Valider la présélection</button>
            <button className="review-reject" disabled={status !== "ready" || !reviewer.trim() || !comment.trim()} onClick={() => submit("refuse")}>Ne pas retenir</button>
          </div>
        </>
      )}
    </section>
  );
}
