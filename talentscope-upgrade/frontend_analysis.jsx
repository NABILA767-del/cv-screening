      {r.analysis && !r.analysis.extraction_failed && (
        <section className="analysis-panel">
          <h3>Détail du score</h3>
          <div className="analysis-metrics">
            <div><b>{s.skills_points ?? "—"}/90</b><span>Compétences</span></div>
            <div><b>{s.experience_points ?? "—"}/10</b><span>Expérience</span></div>
          </div>
          {r.analysis.experience_known === false && <p className="muted">Durée d'expérience non déterminée.</p>}
          <details>
            <summary>Correspondances avec les compétences extraites</summary>
            {(r.analysis.skills || []).map((item) => (
              <div className="analysis-skill" key={item.skill}>
                <b>{item.skill}</b>
                <span>{item.matched ? (item.extracted_matches || []).join(", ") || "Trouvée" : "Non trouvée"}</span>
              </div>
            ))}
          </details>
          <p className="muted">{({mcp_agent: "Formations : agent LLM + MCP", mcp: "Formations : catalogue MCP", unavailable: "Catalogue MCP indisponible", not_needed: "Aucune recherche de formation nécessaire"})[r.analysis.training_source]}</p>
        </section>
      )}
      {r.summary && (
        <section className="analysis-panel">
          <h3>Synthèse générée par IA</h3>
          <p>{r.summary}</p>
          <small className="muted">À vérifier à partir des résultats détaillés ci-dessus.</small>
        </section>
      )}
      {r.analysis?.summary_status === "unavailable" && <p className="muted">Synthèse IA indisponible ; l'explication calculée reste valable.</p>}
      {r.screening_id && <HumanReview key={r.screening_id} screeningId={r.screening_id} />}
