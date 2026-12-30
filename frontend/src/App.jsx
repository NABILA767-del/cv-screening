import { useEffect, useMemo, useState } from "react";

import {
  Users,
  FileText,
  ChartNoAxesCombined,
  Search,
  BriefcaseBusiness,
  ShieldCheck,
  Plus,
  Pencil,
  Trash2,
  ListOrdered,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";

import {
  screenCV,
  getJobs,
  createJob,
  updateJob,
  deleteJob,
  getScreenings,
  deleteScreening,
  getJobRanking,
  getScreeningReview,
  submitScreeningReview,
} from "./api";

const emptyForm = {
  title: "",
  description: "",
  required_skills: "",
  min_years_experience: "0",
};

function errorMessage(error) {
  const detail = error.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(" ; ");
  }

  return typeof detail === "string"
    ? detail
    : "Impossible de joindre l’API. Vérifiez le serveur et la clé API.";
}

export default function App() {
  // Navigation
  const [page, setPage] = useState("Dashboard");

  // Screening
  const [cv, setCv] = useState("");
  const [jobId, setJobId] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [history, setHistory] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");

  // Job management
  const [jobs, setJobs] = useState([]);
  const [jobsLoading, setJobsLoading] = useState(true);
  const [jobsError, setJobsError] = useState("");
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState({ ...emptyForm });
  const [success, setSuccess] = useState("");

  const [selectedScreening, setSelectedScreening] = useState(null);
  const [candidateSearch, setCandidateSearch] = useState("");
  const [decisionFilter, setDecisionFilter] = useState("all");

  const [rankingJobId, setRankingJobId] = useState("");
  const [ranking, setRanking] = useState([]);
  const [rankingLoading, setRankingLoading] = useState(false);
  const [rankingError, setRankingError] = useState("");
  const [rankingDetails, setRankingDetails] = useState(null);

  const job = jobs.find((j) => j.job_id === jobId);

  // Retrieve offers from SQLite through FastAPI
  async function loadJobs() {
    setJobsLoading(true);
    setJobsError("");

    try {
      const data = await getJobs();

      setJobs(data);

      setJobId((current) =>
        data.some((j) => j.job_id === current)
          ? current
          : data[0]?.job_id || "",
      );

      return true;
    } catch (e) {
      setJobsError(errorMessage(e));
      return false;
    } finally {
      setJobsLoading(false);
    }
  }

  // Load offers when the application starts
  useEffect(() => {
    loadJobs();
  }, []);

  // Dashboard statistics
  const stats = useMemo(
    () => ({
      total: history.length,
      short: history.filter((x) => x.decision === "preselectionne").length,
      review: history.filter((x) => x.decision === "revue_humaine").length,
      reject: history.filter((x) => x.decision === "refuse").length,
    }),
    [history],
  );

  // Execute screening
  async function run() {
    setError("");
    setResult(null);

    if (!job) {
      setError("Sélectionnez une offre d’emploi.");
      return;
    }

    if (cv.trim().length < 50) {
      setError("Le CV doit contenir au moins 50 caractères.");
      return;
    }

    if (cv.length > 20000) {
      setError("Le CV ne doit pas dépasser 20 000 caractères.");
      return;
    }

    setLoading(true);

    try {
      const r = await screenCV({
        cv_text: cv,
        job_id: Number(jobId),
      });

      setResult(r);

      await loadHistory();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setLoading(false);
    }
  }

  // Open the creation form
  function openCreateForm() {
    setEditingId(null);
    setForm({ ...emptyForm });
    setShowForm(true);
    setJobsError("");
    setSuccess("");
  }

  // Open the editing form
  function openEditForm(job) {
    setEditingId(job.job_id);

    setForm({
      title: job.title,
      description: job.description || "",
      required_skills: job.required_skills.join("\n"),
      min_years_experience: String(job.min_years_experience),
    });

    setShowForm(true);
    setJobsError("");
    setSuccess("");
  }

  // Close the form
  function closeForm() {
    setShowForm(false);
    setEditingId(null);
    setForm({ ...emptyForm });
  }

  // Update form fields
  function changeField(e) {
    const { name, value } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  // Create or update an offer
  async function saveJob(e) {
    e.preventDefault();

    setJobsError("");
    setSuccess("");

    const skills = [
      ...new Set(
        form.required_skills
          .split(/[,\n]/)
          .map((skill) => skill.trim())
          .filter(Boolean),
      ),
    ];

    const years = Number(form.min_years_experience);

    if (!form.title.trim()) {
      setJobsError("Le titre est obligatoire.");
      return;
    }

    if (skills.length === 0) {
      setJobsError("Ajoutez au moins une compétence obligatoire.");
      return;
    }

    if (
      form.min_years_experience.trim() === "" ||
      !Number.isFinite(years) ||
      years < 0
    ) {
      setJobsError("L’expérience doit être un nombre positif ou nul.");
      return;
    }

    const payload = {
      title: form.title.trim(),
      description: form.description.trim(),
      required_skills: skills,
      min_years_experience: years,
    };

    setSaving(true);

    try {
      if (editingId !== null) {
        await updateJob(editingId, payload);
        setSuccess("Offre modifiée avec succès.");
      } else {
        await createJob(payload);
        setSuccess("Offre créée avec succès.");
      }

      closeForm();
      setResult(null);

      await loadJobs();
    } catch (e) {
      setJobsError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  // Delete an offer
  async function removeJob(job) {
    const confirmed = window.confirm(
      `Voulez-vous supprimer l’offre "${job.title}" ?`,
    );

    if (!confirmed) return;

    setJobsError("");
    setSuccess("");
    setSaving(true);

    try {
      await deleteJob(job.job_id);

      setSuccess("Offre supprimée avec succès.");
      setResult(null);

      if (editingId === job.job_id) {
        closeForm();
      }

      await loadJobs();
    } catch (e) {
      setJobsError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  const nav = [
    ["Dashboard", ChartNoAxesCombined],
    ["Screening", Search],
    ["Candidats", Users],
    ["Offres", BriefcaseBusiness],
    ["Classement", ListOrdered],
  ];

  const chartData = [
    { name: "Présélectionné", n: stats.short },
    { name: "Revue humaine", n: stats.review },
    { name: "Refusé", n: stats.reject },
  ];

  async function loadHistory() {
    setHistoryLoading(true);
    setHistoryError("");

    try {
      const records = await getScreenings();

      const formattedHistory = records.map((record) => ({
        ...record.result_json,
        screening_id: record.id,
        candidate_id: record.candidate_id,
        candidate_reference: record.candidate_reference,
        job_id: record.job_id,
        job_title: record.job_snapshot.title,
        created_at: record.created_at,
      }));

      setHistory(formattedHistory);
    } catch (err) {
      setHistoryError(errorMessage(err));
    } finally {
      setHistoryLoading(false);
    }
  }
  useEffect(() => {
    loadHistory();
  }, []);

  const filteredHistory = history.filter((item) => {
    const search = candidateSearch.toLowerCase().trim();

    const matchesSearch =
      (item.candidate_reference || "").toLowerCase().includes(search) ||
      (item.job_title || "").toLowerCase().includes(search);

    const matchesDecision =
      decisionFilter === "all" || item.decision === decisionFilter;

    return matchesSearch && matchesDecision;
  });

  async function removeScreening(screeningId) {
    const confirmed = window.confirm(
      "Voulez-vous vraiment supprimer cette analyse ?",
    );

    if (!confirmed) return;

    try {
      await deleteScreening(screeningId);

      if (selectedScreening?.screening_id === screeningId) {
        setSelectedScreening(null);
      }

      await loadHistory();
    } catch (err) {
      setHistoryError(errorMessage(err));
    }
  }
  useEffect(() => {
    if (page !== "Classement") return;

    let cancelled = false;

    setRanking([]);
    setRankingError("");
    setRankingDetails(null);

    if (!rankingJobId) {
      setRankingLoading(false);
      return;
    }

    setRankingLoading(true);

    getJobRanking(rankingJobId)
      .then((records) => {
        if (!cancelled) {
          setRanking(records);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setRankingError(errorMessage(err));
        }
      })
      .finally(() => {
        if (!cancelled) {
          setRankingLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [rankingJobId, page, history]);
  const rankedScores = ranking
    .map((item) => item.score)
    .filter((score) => Number.isFinite(score));

  const rankingAverage = rankedScores.length
    ? (
        rankedScores.reduce((sum, score) => sum + score, 0) /
        rankedScores.length
      ).toFixed(1)
    : "—";

  const rankingBest = rankedScores.length ? Math.max(...rankedScores) : "—";

  return (
    <div className="layout">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">CV</div>

          <div>
            <b>TalentScope</b>
            <small>CV Screening AI</small>
          </div>
        </div>

        <div className="navlabel">ESPACE DE TRAVAIL</div>

        {nav.map(([name, Icon]) => (
          <button
            className={"nav " + (page === name ? "active" : "")}
            onClick={() => setPage(name)}
            key={name}
          >
            <Icon size={18} />
            {name}
          </button>
        ))}

        <div className="sidefoot">
          <ShieldCheck size={17} />
          Décision assistée, revue humaine
        </div>
      </aside>

      <main className="main">
        {/* HEADER */}
        <header>
          <div>
            <span className="eyebrow">PLATEFORME DE RECRUTEMENT</span>

            <h1>{page}</h1>
          </div>

          <div className="avatar">TS</div>
        </header>

        {/* DASHBOARD */}
        {page === "Dashboard" && (
          <>
            <section className="welcome">
              <div>
                <span className="pill">● SYSTÈME DE SCREENING</span>

                <h2>Bienvenue sur votre espace de présélection</h2>

                <p>
                  Analysez les CV, comparez les compétences et consultez les
                  résultats expliqués.
                </p>

                <button
                  className="primary"
                  onClick={() => setPage("Screening")}
                >
                  Commencer un screening →
                </button>
              </div>

              <div className="welcomeIcon">
                <ChartNoAxesCombined size={66} />
              </div>
            </section>

            <section className="cards">
              <Stat
                icon={BriefcaseBusiness}
                label="Offres disponibles"
                value={jobsError || jobsLoading ? "—" : jobs.length}
              />

              <Stat
                icon={FileText}
                label="CV analysés dans cette session"
                value={stats.total}
              />

              <Stat icon={Users} label="Présélectionnés" value={stats.short} />

              <Stat icon={Search} label="À revoir" value={stats.review} />

              <Stat
                icon={BriefcaseBusiness}
                label="Non retenus"
                value={stats.reject}
              />
            </section>

            <section className="panels">
              <div className="panel">
                <h3>Décisions de screening</h3>

                <p className="muted">Résultats de la session actuelle</p>

                <div className="chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData}>
                      <XAxis dataKey="name" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />

                      <Bar dataKey="n" fill="#5367d9" radius={[7, 7, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="panel">
                <h3>Répartition des décisions</h3>

                <p className="muted">Sur les CV traités dans cette session</p>

                <div className="chart">
                  {stats.total === 0 ? (
                    <p className="muted">Aucune analyse disponible.</p>
                  ) : (
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={chartData}
                          dataKey="n"
                          nameKey="name"
                          outerRadius={90}
                          label
                        >
                          {["#5367d9", "#e5a33d", "#e16c73"].map((color, i) => (
                            <Cell key={i} fill={color} />
                          ))}
                        </Pie>

                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </div>
            </section>
          </>
        )}

        {/* SCREENING PAGE */}
        {page === "Screening" && (
          <section className="panel screening">
            <h2>Nouvelle analyse de CV</h2>

            <p className="muted">
              Choisissez une offre enregistrée puis collez le texte du CV.
            </p>

            {jobsLoading && <p className="muted">Chargement des offres...</p>}

            {jobsError && (
              <>
                <p className="error">{jobsError}</p>

                <button className="secondary" onClick={loadJobs}>
                  Réessayer
                </button>
              </>
            )}

            {!jobsLoading && !jobsError && jobs.length === 0 && (
              <div className="empty-state">
                <p>Aucune offre disponible.</p>

                <button
                  className="primary"
                  onClick={() => {
                    setPage("Offres");
                    openCreateForm();
                  }}
                >
                  Créer une offre
                </button>
              </div>
            )}

            <label htmlFor="screen-job">Offre d’emploi</label>

            <select
              id="screen-job"
              value={jobId}
              disabled={jobsLoading || loading || !!jobsError}
              onChange={(e) => {
                setJobId(e.target.value);
                setResult(null);
                setError("");
              }}
            >
              <option value="">Sélectionner une offre</option>

              {jobs.map((j) => (
                <option value={j.job_id} key={j.job_id}>
                  {j.title}
                </option>
              ))}
            </select>

            {job && (
              <div className="selected-job">
                <b>Compétences obligatoires</b>

                <div className="skill-tags">
                  {job.required_skills.map((skill) => (
                    <span className="skill-tag" key={skill}>
                      {skill}
                    </span>
                  ))}
                </div>

                <p className="muted">
                  Expérience minimale : {job.min_years_experience} ans
                </p>
              </div>
            )}

            <label htmlFor="cv-text">Contenu du CV</label>

            <textarea
              id="cv-text"
              value={cv}
              disabled={loading}
              onChange={(e) => {
                setCv(e.target.value);
                setResult(null);
              }}
              placeholder="Collez ici le texte anonymisé du CV..."
            />

            <button
              className="primary"
              disabled={loading || jobsLoading || !!jobsError || !job}
              onClick={run}
            >
              {loading ? "Analyse en cours…" : "Lancer le screening →"}
            </button>

            {error && <p className="error">{error}</p>}

            {result && <Result result={result} />}
          </section>
        )}

        {/* CANDIDATES PAGE */}
        {page === "Candidats" && (
          <section>
            <div className="jobs-header">
              <div>
                <h2>Candidats</h2>
                <p className="muted">Historique des analyses de candidatures</p>
              </div>

              <button className="secondary" onClick={loadHistory}>
                Actualiser
              </button>
            </div>

            {/* Statistics */}

            <div className="candidate-stats">
              <div className="panel">
                <p className="muted">Analyses</p>
                <h2>{history.length}</h2>
              </div>

              <div className="panel">
                <p className="muted">Présélections</p>
                <h2>
                  {
                    history.filter((h) => h.decision === "preselectionne")
                      .length
                  }
                </h2>
              </div>

              <div className="panel">
                <p className="muted">Revues humaines</p>
                <h2>
                  {history.filter((h) => h.decision === "revue_humaine").length}
                </h2>
              </div>

              <div className="panel">
                <p className="muted">Refus recommandés</p>
                <h2>{history.filter((h) => h.decision === "refuse").length}</h2>
              </div>
            </div>

            {/* Search and filters */}

            <div className="candidate-filters">
              <input
                type="text"
                placeholder="Rechercher un candidat ou une offre..."
                value={candidateSearch}
                onChange={(e) => setCandidateSearch(e.target.value)}
              />

              <select
                value={decisionFilter}
                onChange={(e) => setDecisionFilter(e.target.value)}
              >
                <option value="all">Toutes les décisions</option>
                <option value="preselectionne">Présélectionnés</option>
                <option value="revue_humaine">Revue humaine</option>
                <option value="refuse">Refus recommandés</option>
              </select>
            </div>

            {/* Loading and errors */}

            {historyLoading && (
              <div className="panel">Chargement des analyses...</div>
            )}

            {historyError && <div className="err">{historyError}</div>}

            {!historyLoading && filteredHistory.length === 0 && (
              <div className="panel empty-state">
                <Users size={40} />
                <h3>Aucune analyse trouvée</h3>
                <p className="muted">
                  Les résultats des screenings apparaîtront ici.
                </p>
              </div>
            )}

            {/* Candidate cards */}

            {!historyLoading && (
              <div className="candidate-grid">
                {filteredHistory.map((item) => {
                  const score = item.score?.score ?? null;

                  const labels = {
                    preselectionne: "Présélectionné",
                    revue_humaine: "Revue humaine",
                    refuse: "Refus recommandé",
                  };

                  return (
                    <div
                      className="panel candidate-card"
                      key={item.screening_id}
                    >
                      <div className="candidate-header">
                        <div className="candidate-avatar">
                          <Users size={23} />
                        </div>

                        <div className="candidate-info">
                          <h3>{item.candidate_reference}</h3>
                          <p className="muted">{item.job_title}</p>
                        </div>

                        <strong className={`candidate-score ${item.decision}`}>
                          {score === null ? "N/A" : `${score}/100`}
                        </strong>
                      </div>

                      {score !== null && (
                        <div className="candidate-progress">
                          <div
                            className={`candidate-progress-fill ${item.decision}`}
                            style={{ width: `${score}%` }}
                          />
                        </div>
                      )}

                      <div className="candidate-meta">
                        <span className={`decision-badge ${item.decision}`}>
                          {labels[item.decision] || item.decision}
                        </span>

                        <span className="muted">
                          {item.created_at
                            ? new Date(
                                item.created_at.replace(" ", "T") + "Z",
                              ).toLocaleDateString("fr-FR")
                            : "—"}
                        </span>
                      </div>

                      <div className="candidate-actions">
                        <button
                          className="secondary"
                          onClick={() => setSelectedScreening(item)}
                        >
                          Voir les détails
                        </button>

                        <button
                          className="danger"
                          onClick={() => removeScreening(item.screening_id)}
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Screening details */}

            {selectedScreening && (
              <div
                className="modal-overlay"
                onClick={() => setSelectedScreening(null)}
              >
                <div
                  className="modal-content"
                  onClick={(e) => e.stopPropagation()}
                  role="dialog"
                  aria-modal="true"
                  aria-label="Détails de l'analyse"
                >
                  <div className="jobs-header">
                    <div>
                      <h2>Détails de l'analyse</h2>
                      <p className="muted">
                        {selectedScreening.candidate_reference}
                        {" — "}
                        {selectedScreening.job_title}
                      </p>
                    </div>

                    <button
                      className="secondary"
                      onClick={() => setSelectedScreening(null)}
                    >
                      Fermer
                    </button>
                  </div>

                  <Result result={selectedScreening} />
                </div>
              </div>
            )}
          </section>
        )}

        {/* JOB MANAGEMENT PAGE */}
        {page === "Offres" && (
          <>
            <div className="jobs-header">
              <div>
                <h2>Gestion des offres</h2>

                <p className="muted">
                  Créez et gérez vos offres de recrutement.
                </p>
              </div>

              <button
                className="primary action-button"
                onClick={openCreateForm}
                disabled={saving || loading}
              >
                <Plus size={18} />
                Nouvelle offre
              </button>
            </div>

            {success && <div className="success-message">{success}</div>}

            {jobsError && <p className="error">{jobsError}</p>}

            {/* CREATE / EDIT FORM */}
            {showForm && (
              <section className="panel job-form">
                <h2>
                  {editingId !== null
                    ? "Modifier l’offre"
                    : "Nouvelle offre d’emploi"}
                </h2>

                <form onSubmit={saveJob}>
                  <label htmlFor="job-title">Intitulé du poste *</label>

                  <input
                    id="job-title"
                    name="title"
                    value={form.title}
                    onChange={changeField}
                    placeholder="Ex : Data Engineer"
                    maxLength={200}
                    required
                  />

                  <label htmlFor="job-description">Description du poste</label>

                  <textarea
                    id="job-description"
                    name="description"
                    value={form.description}
                    onChange={changeField}
                    placeholder="Décrivez les missions du poste..."
                    rows={4}
                  />

                  <label htmlFor="job-skills">Compétences obligatoires *</label>

                  <textarea
                    id="job-skills"
                    name="required_skills"
                    value={form.required_skills}
                    onChange={changeField}
                    placeholder="Python, SQL, Spark, Kafka"
                    rows={4}
                    required
                  />

                  <p className="muted">
                    Séparez les compétences par une virgule ou un retour à la
                    ligne.
                  </p>

                  <label htmlFor="job-years">
                    Expérience minimale (années)
                  </label>

                  <input
                    id="job-years"
                    type="number"
                    name="min_years_experience"
                    value={form.min_years_experience}
                    onChange={changeField}
                    min="0"
                    step="0.5"
                    required
                  />

                  <div className="form-actions">
                    <button
                      type="submit"
                      className="primary"
                      disabled={saving || loading}
                    >
                      {saving
                        ? "Enregistrement..."
                        : editingId !== null
                          ? "Enregistrer les modifications"
                          : "Créer l’offre"}
                    </button>

                    <button
                      type="button"
                      className="secondary"
                      disabled={saving}
                      onClick={closeForm}
                    >
                      Annuler
                    </button>
                  </div>
                </form>
              </section>
            )}

            {/* LOADING STATE */}
            {jobsLoading && (
              <section className="panel">Chargement des offres...</section>
            )}

            {/* RETRY */}
            {jobsError && !jobsLoading && (
              <button
                className="secondary"
                onClick={loadJobs}
                disabled={saving}
              >
                Actualiser les offres
              </button>
            )}

            {/* EMPTY STATE */}
            {!jobsLoading && !jobsError && jobs.length === 0 && (
              <section className="panel empty-state">
                <BriefcaseBusiness size={40} />

                <h3>Aucune offre enregistrée</h3>

                <p className="muted">
                  Créez votre première offre pour commencer.
                </p>

                <button className="primary" onClick={openCreateForm}>
                  Créer une offre
                </button>
              </section>
            )}

            {/* JOB CARDS */}
            {!jobsLoading && (
              <section className="cards jobcards">
                {jobs.map((j) => (
                  <div className="panel job-card" key={j.job_id}>
                    <div className="job-card-icon">
                      <BriefcaseBusiness size={23} />
                    </div>

                    <h3>{j.title}</h3>

                    <p className="muted">
                      {j.description || "Aucune description"}
                    </p>

                    <b>Compétences obligatoires</b>

                    <div className="skill-tags">
                      {j.required_skills.map((skill) => (
                        <span className="skill-tag" key={skill}>
                          {skill}
                        </span>
                      ))}
                    </div>

                    <p className="muted">
                      Expérience minimale : {j.min_years_experience} ans
                    </p>

                    <div className="job-actions">
                      <button
                        className="secondary action-button"
                        disabled={saving || loading}
                        onClick={() => openEditForm(j)}
                      >
                        <Pencil size={15} />
                        Modifier
                      </button>

                      <button
                        className="danger action-button"
                        disabled={saving || loading}
                        onClick={() => removeJob(j)}
                      >
                        <Trash2 size={15} />
                        Supprimer
                      </button>
                    </div>

                    <button
                      className="primary full-width"
                      disabled={saving || loading || !!jobsError}
                      onClick={() => {
                        setJobId(j.job_id);
                        setResult(null);
                        setError("");
                        setPage("Screening");
                      }}
                    >
                      Analyser un CV →
                    </button>
                  </div>
                ))}
              </section>
            )}
          </>
        )}

        {/* RANKING PAGE */}

        {page === "Classement" && (
          <section>
            <div className="jobs-header">
              <div>
                <h2>Classement des candidats</h2>
                <p className="muted">
                  Comparez les candidatures pour une offre.
                </p>
              </div>
            </div>

            <div className="panel ranking-selector">
              <label htmlFor="ranking-job">Offre d'emploi</label>

              <select
                id="ranking-job"
                value={rankingJobId}
                onChange={(e) => setRankingJobId(e.target.value)}
              >
                <option value="">Sélectionner une offre</option>

                {jobs.map((j) => (
                  <option key={j.job_id} value={j.job_id}>
                    {j.title}
                  </option>
                ))}
              </select>
            </div>

            {rankingLoading && (
              <div className="panel">Chargement du classement...</div>
            )}

            {rankingError && <p className="error">{rankingError}</p>}

            {rankingJobId && !rankingLoading && !rankingError && (
              <>
                <div className="candidate-stats">
                  <div className="panel">
                    <p className="muted">Candidats</p>
                    <h2>{ranking.length}</h2>
                  </div>

                  <div className="panel">
                    <p className="muted">Score moyen</p>
                    <h2>{rankingAverage}</h2>
                  </div>

                  <div className="panel">
                    <p className="muted">Score maximal</p>
                    <h2>{rankingBest}</h2>
                  </div>
                </div>

                {ranking.length === 0 ? (
                  <div className="panel empty-state">
                    <Users size={40} />
                    <h3>Aucune candidature analysée</h3>
                    <p className="muted">Analysez des CV pour cette offre.</p>
                  </div>
                ) : (
                  <div className="panel ranking-table-wrapper">
                    <table className="ranking-table">
                      <thead>
                        <tr>
                          <th>Rang</th>
                          <th>Candidat</th>
                          <th>Compétences</th>
                          <th>Expérience</th>
                          <th>Score</th>
                          <th>Recommandation</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>
                        {ranking.map((item, index) => {
                          const details = item.result_json;
                          const score = details.score || {};

                          const matched = score.matched_skills?.length ?? 0;

                          const required =
                            item.job_snapshot.required_skills?.length ?? 0;

                          const labels = {
                            preselectionne: "Présélectionné",
                            revue_humaine: "Revue humaine",
                            refuse: "Refus recommandé",
                          };

                          return (
                            <tr key={item.id}>
                              <td>
                                <span className="rank-number">
                                  {item.score == null ? "—" : `#${index + 1}`}
                                </span>
                              </td>

                              <td>
                                <strong>{item.candidate_reference}</strong>
                              </td>

                              <td>
                                {item.score == null
                                  ? "—"
                                  : `${matched}/${required}`}
                              </td>

                              <td>{score.years_experience ?? "—"} ans</td>

                              <td>
                                <div className="ranking-score">
                                  <strong>{item.score ?? "—"}/100</strong>

                                  {item.score != null && (
                                    <div className="candidate-progress">
                                      <div
                                        className={`candidate-progress-fill ${item.decision}`}
                                        style={{
                                          width: `${item.score}%`,
                                        }}
                                      />
                                    </div>
                                  )}
                                </div>
                              </td>

                              <td>
                                <span
                                  className={`decision-badge ${item.decision}`}
                                >
                                  {labels[item.decision]}
                                </span>
                              </td>

                              <td>
                                <button
                                  className="secondary"
                                  onClick={() => setRankingDetails(item)}
                                >
                                  Détails
                                </button>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}

                <p className="muted ranking-note">
                  Le classement constitue une aide à la décision. Les
                  recommandations doivent être examinées par un recruteur.
                </p>
              </>
            )}

            {rankingDetails && (
              <div
                className="modal-overlay"
                onClick={() => setRankingDetails(null)}
              >
                <div
                  className="modal-content"
                  onClick={(e) => e.stopPropagation()}
                  role="dialog"
                  aria-modal="true"
                  aria-label="Détails du candidat"
                >
                  <div className="jobs-header">
                    <div>
                      <h2>Détails du candidat</h2>

                      <p className="muted">
                        {rankingDetails.candidate_reference}
                        {" — "}
                        {rankingDetails.job_snapshot.title}
                      </p>
                    </div>

                    <button
                      className="secondary"
                      onClick={() => setRankingDetails(null)}
                    >
                      Fermer
                    </button>
                  </div>

                  <Result
                    result={{
                      ...rankingDetails.result_json,
                      screening_id:
                        rankingDetails.id ?? rankingDetails.screening_id,
                    }}
                  />
                </div>
              </div>
            )}
          </section>
        )}
        <footer>
          TalentScope · React + FastAPI + SQLite · Les décisions doivent être
          validées par une personne.
        </footer>
      </main>
    </div>
  );
}

// Dashboard statistics component
function Stat({ icon: Icon, label, value }) {
  return (
    <div className="stat">
      <div className="statIcon">
        <Icon size={19} />
      </div>

      <div>
        <strong>{value}</strong>
        <span>{label}</span>
      </div>
    </div>
  );
}

// Screening result component
function Result({ result: r }) {
  const s = r.score || {};

  const decisions = {
    preselectionne: "Présélection recommandée",
    revue_humaine: "Revue humaine nécessaire",
    refuse: "Correspondance insuffisante",
  };

  return (
    <div className="result">
      <div className="resulttop">
        <div>
          <span className="eyebrow">RÉSULTAT DE L’ANALYSE</span>

          <h2>{decisions[r.decision] || r.decision}</h2>
        </div>

        <div className="score">
          {s.score ?? "—"}
          <small>/100</small>
        </div>
      </div>

      <p>{r.explanation || "Aucune explication fournie."}</p>
      {r.analysis && !r.analysis.extraction_failed && (
        <section className="analysis-panel">
          <h3>Détail du score</h3>
          <div className="analysis-metrics">
            <div>
              <b>{s.skills_points ?? "—"}/90</b>
              <span>Compétences</span>
            </div>
            <div>
              <b>{s.experience_points ?? "—"}/10</b>
              <span>Expérience</span>
            </div>
          </div>
          {r.analysis.experience_known === false && (
            <p className="muted">Durée d'expérience non déterminée.</p>
          )}
          <details>
            <summary>Correspondances avec les compétences extraites</summary>
            {(r.analysis.skills || []).map((item) => (
              <div className="analysis-skill" key={item.skill}>
                <b>{item.skill}</b>
                <span>
                  {item.matched
                    ? (item.extracted_matches || []).join(", ") || "Trouvée"
                    : "Non trouvée"}
                </span>
              </div>
            ))}
          </details>
          <p className="muted">
            {
              {
                mcp_agent: "Formations : agent LLM + MCP",
                mcp: "Formations : catalogue MCP",
                unavailable: "Catalogue MCP indisponible",
                not_needed: "Aucune recherche de formation nécessaire",
              }[r.analysis.training_source]
            }
          </p>
        </section>
      )}
      {r.summary && (
        <section className="analysis-panel">
          <h3>Synthèse générée par IA</h3>
          <p>{r.summary}</p>
          <small className="muted">
            À vérifier à partir des résultats détaillés ci-dessus.
          </small>
        </section>
      )}
      {r.analysis?.summary_status === "unavailable" && (
        <p className="muted">
          Synthèse IA indisponible ; l'explication calculée reste valable.
        </p>
      )}
      {r.screening_id && r.decision === "revue_humaine" && (
        <HumanReview key={r.screening_id} screeningId={r.screening_id} />
      )}

      {r.score && (
        <div className="skillcols">
          <div>
            <b>Compétences trouvées</b>

            <p>{(s.matched_skills || []).join(", ") || "—"}</p>
          </div>

          <div>
            <b>Compétences manquantes</b>

            <p>{(s.missing_skills || []).join(", ") || "—"}</p>
          </div>
        </div>
      )}

      {Object.keys(r.suggestions || {}).length > 0 && (
        <div className="training-suggestions">
          <h3>Formations recommandées</h3>

          {Object.entries(r.suggestions).map(([skill, training]) => (
            <div className="training-item" key={skill}>
              <b>{skill}</b>
              <p>{training}</p>
            </div>
          ))}
        </div>
      )}

      <p className="muted">
        Ce résultat constitue une recommandation. La décision finale appartient
        au recruteur.
      </p>
    </div>
  );
}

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
    getScreeningReview(screeningId)
      .then((data) => {
        if (active) {
          setReview(data.review);
          setStatus("ready");
        }
      })
      .catch((e) => {
        if (active) {
          setError(errorMessage(e));
          setStatus("error");
        }
      });
    return () => {
      active = false;
    };
  }, [screeningId]);

  async function submit(verdict) {
    if (!reviewer.trim() || !comment.trim()) {
      setError("Indiquez votre référence et justifiez votre avis.");
      return;
    }
    setStatus("saving");
    setError("");
    try {
      const saved = await submitScreeningReview(screeningId, {
        verdict,
        reviewer,
        comment,
      });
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
      {error && (
        <p role="alert" className="review-error">
          {error}
        </p>
      )}
      {review && (
        <div className="review-record">
          <b>
            {review.verdict === "preselectionne"
              ? "Présélection validée"
              : "Non retenu après revue"}
          </b>
          <p>{review.comment}</p>
          <small>
            Référence : {review.reviewer} · {review.reviewed_at}
          </small>
          <p className="muted">
            Le score et la recommandation automatique restent inchangés.
          </p>
        </div>
      )}
      {!review && ["ready", "saving"].includes(status) && (
        <>
          <p>
            Vérifiez le CV original et les critères de l'offre avant de rendre
            votre avis.
          </p>
          <label>
            Référence du relecteur
            <input
              maxLength={100}
              value={reviewer}
              onChange={(e) => setReviewer(e.target.value)}
            />
          </label>
          <label>
            Justification
            <textarea
              maxLength={1000}
              rows={3}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
            />
          </label>
          <div className="review-actions">
            <button
              className="review-accept"
              disabled={
                status !== "ready" || !reviewer.trim() || !comment.trim()
              }
              onClick={() => submit("preselectionne")}
            >
              Valider la présélection
            </button>
            <button
              className="review-reject"
              disabled={
                status !== "ready" || !reviewer.trim() || !comment.trim()
              }
              onClick={() => submit("refuse")}
            >
              Ne pas retenir
            </button>
          </div>
        </>
      )}
    </section>
  );
}
