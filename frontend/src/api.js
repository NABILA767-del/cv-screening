import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
  headers: {
    "X-API-Key": import.meta.env.VITE_API_KEY,
  },
});

// Screening
export async function screenCV(payload) {
  const { data } = await api.post("/screen/job", payload);
  return data;
}

// Health check
export async function health() {
  const { data } = await api.get("/health");
  return data;
}

// Retrieve all job offers
export async function getJobs() {
  const { data } = await api.get("/jobs");
  return data;
}

// Retrieve one job offer
export async function getJob(jobId) {
  const { data } = await api.get(`/jobs/${jobId}`);
  return data;
}

// Create a job offer
export async function createJob(payload) {
  const { data } = await api.post("/jobs", payload);
  return data;
}

// Update a job offer
export async function updateJob(jobId, payload) {
  const { data } = await api.put(`/jobs/${jobId}`, payload);
  return data;
}

// Delete a job offer
export async function deleteJob(jobId) {
  const { data } = await api.delete(`/jobs/${jobId}`);
  return data;
}
export async function getCandidates() {
  const { data } = await api.get("/candidates");
  return data;
}

export async function getScreenings() {
  const { data } = await api.get("/screenings");
  return data;
}

export async function getScreening(screeningId) {
  const { data } = await api.get(`/screenings/${screeningId}`);
  return data;
}

export async function getCandidateScreenings(candidateId) {
  const { data } = await api.get(`/candidates/${candidateId}/screenings`);
  return data;
}

export async function deleteCandidate(candidateId) {
  const { data } = await api.delete(`/candidates/${candidateId}`);
  return data;
}

export async function deleteScreening(screeningId) {
  const { data } = await api.delete(`/screenings/${screeningId}`);
  return data;
}

export async function getJobRanking(jobId) {
  const { data } = await api.get(`/jobs/${jobId}/ranking`);
  return data;
}


// Human review endpoints
export async function getScreeningReview(screeningId) {
  const { data } = await api.get(`/screenings/${screeningId}/review`, {
    headers: { "X-API-Key": import.meta.env.VITE_API_KEY },
  });
  return data;
}
export async function submitScreeningReview(screeningId, payload) {
  const { data } = await api.post(`/screenings/${screeningId}/review`, payload, {
    headers: { "X-API-Key": import.meta.env.VITE_API_KEY },
  });
  return data;
}
