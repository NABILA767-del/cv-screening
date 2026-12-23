import axios from 'axios';
const api = axios.create({baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'});
export async function screenCV(payload) {
  const key = import.meta.env.VITE_API_KEY;
  const {data} = await api.post('/screen', payload, {headers:{'X-API-Key':key}});
  return data;
}
export async function health() { const {data}=await api.get('/health'); return data; }