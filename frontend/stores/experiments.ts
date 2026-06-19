import { defineStore } from 'pinia'
import type { Experiment, Project, ExpStep, ExpNote, ExpFile, Comment, PaginatedResponse } from '~/types'

export const useExperimentsStore = defineStore('experiments', () => {
  const experiments = ref<Experiment[]>([]); const total = ref(0); const page = ref(1); const pages = ref(1); const loading = ref(false)
  const projects = ref<Project[]>([]); const activeExperiment = ref<Experiment | null>(null); const activeExperimentLoading = ref(false)
  const ws = ref<WebSocket | null>(null); const wsConnected = ref(false); const wsReconnectAttempts = ref(0)

  function getApi() { const { $api } = useNuxtApp(); return $api as ReturnType<typeof $fetch.create> }
  function getToken(): string | null { try { return useAuthStore().accessToken } catch { return null } }

  async function fetchProjects() { projects.value = (await getApi()<Project[]>('/api/projects')) || [] }
  async function createProject(d: Partial<Project>) { const p = await getApi()<Project>('/api/projects',{method:'POST',body:d}); projects.value.unshift(p); return p }
  async function updateProject(id: string, d: Partial<Project>) { const u = await getApi()<Project>(`/api/projects/${id}`,{method:'PATCH',body:d}); const i = projects.value.findIndex(p=>p.id===id); if(i!==-1) projects.value[i]=u; return u }
  async function deleteProject(id: string) { await getApi()(`/api/projects/${id}`,{method:'DELETE'}); projects.value=projects.value.filter(p=>p.id!==id) }
  async function archiveProject(id: string) { const u = await getApi()<Project>(`/api/projects/${id}/archive`,{method:'POST'}); const i = projects.value.findIndex(p=>p.id===id); if(i!==-1) projects.value[i]=u; return u }

  async function fetchExperiments(params: any={}) {
    loading.value=true
    try {
      const q = new URLSearchParams()
      if(params.project_id) q.set('project_id',params.project_id)
      if(params.status) q.set('status_filter',params.status)
      if(params.search) q.set('search',params.search)
      q.set('page',String(params.page||1)); q.set('limit',String(params.limit||20))
      const res = await getApi()<PaginatedResponse<Experiment>>(`/api/experiments?${q}`)
      experiments.value=res.items; total.value=res.total; page.value=res.page; pages.value=res.pages
    } finally { loading.value=false }
  }

  async function createExperiment(d: Partial<Experiment>) { return await getApi()<Experiment>('/api/experiments',{method:'POST',body:d}) }
  async function updateExperiment(id: string, d: Partial<Experiment>): Promise<Experiment> { const u = await getApi()<Experiment>(`/api/experiments/${id}`,{method:'PATCH',body:d}); if(activeExperiment.value?.id===id) activeExperiment.value=u; return u }
  async function deleteExperiment(id: string) { await getApi()(`/api/experiments/${id}`,{method:'DELETE'}); experiments.value=experiments.value.filter(e=>e.id!==id); if(activeExperiment.value?.id===id) activeExperiment.value=null }
  async function changeStatus(id: string, status: string) { const u = await getApi()<Experiment>(`/api/experiments/${id}/status`,{method:'PATCH',body:{status}}); if(activeExperiment.value?.id===id) activeExperiment.value=u; const i=experiments.value.findIndex(e=>e.id===id); if(i!==-1) experiments.value[i]=u; return u }

  async function fetchExperiment(id: string) { activeExperimentLoading.value=true; try { activeExperiment.value = await getApi()<Experiment>(`/api/experiments/${id}`) } finally { activeExperimentLoading.value=false } }

  async function addStep(eid: string, desc: string, order?: number) { const s = await getApi()<ExpStep>(`/api/experiments/${eid}/steps`,{method:'POST',body:{description:desc,step_order:order}}); if(activeExperiment.value?.id===eid && activeExperiment.value.steps) activeExperiment.value.steps.push(s); return s }
  async function toggleStep(eid: string, sid: string) { const s = await getApi()<ExpStep>(`/api/experiments/${eid}/steps/${sid}/toggle`,{method:'PATCH'}); if(activeExperiment.value?.id===eid && activeExperiment.value.steps) { const i=activeExperiment.value.steps.findIndex(x=>x.id===sid); if(i!==-1) activeExperiment.value.steps[i]=s } return s }
  async function deleteStep(eid: string, sid: string) { await getApi()(`/api/experiments/${eid}/steps/${sid}`,{method:'DELETE'}); if(activeExperiment.value?.id===eid && activeExperiment.value.steps) activeExperiment.value.steps=activeExperiment.value.steps.filter(s=>s.id!==sid) }

  async function fetchNotes(eid: string, nt?: string): Promise<ExpNote[]> { const q = nt?`?type=${nt}`:''; return await getApi()<ExpNote[]>(`/api/experiments/${eid}/notes${q}`) }
  async function addNote(eid: string, text: string, nt='observation') { const n = await getApi()<ExpNote>(`/api/experiments/${eid}/notes`,{method:'POST',body:{text,note_type:nt}}); if(activeExperiment.value?.id===eid && activeExperiment.value.notes) activeExperiment.value.notes.unshift(n); return n }

  async function addComment(eid: string, text: string) { const c = await getApi()<Comment>(`/api/experiments/${eid}/comments`,{method:'POST',body:{text}}); if(activeExperiment.value?.id===eid) { if(!activeExperiment.value.comments) activeExperiment.value.comments=[]; activeExperiment.value.comments.push(c) } return c }

  async function updateProducts(eid: string, products: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/products`,{method:'PUT',body:{products}}); if(activeExperiment.value?.id===eid) activeExperiment.value.products_used=r.products }
  async function updateAnimalsUsed(eid: string, animals: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/animals-used`,{method:'PUT',body:{animals}}); if(activeExperiment.value?.id===eid) activeExperiment.value.animals_used=r.animals }
  async function updateFigures(eid: string, figures: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/figures`,{method:'PUT',body:{figures}}); if(activeExperiment.value?.id===eid) activeExperiment.value.figures=r.figures }

  async function uploadFile(eid: string, file: File): Promise<ExpFile> { const f = new FormData(); f.append('file',file); const r = await getApi()<ExpFile>(`/api/experiments/${eid}/files`,{method:'POST',body:f}); if(activeExperiment.value?.id===eid) { if(!activeExperiment.value.files) activeExperiment.value.files=[]; activeExperiment.value.files.unshift(r) } return r }
  async function updateFileCategory(eid: string, fid: string, cat: string) { await getApi()(`/api/experiments/${eid}/files/${fid}`,{method:'PATCH',body:{category:cat}}); if(activeExperiment.value?.id===eid && activeExperiment.value.files) { const x=activeExperiment.value.files.find(y=>y.id===fid); if(x) x.category=cat } }
  async function deleteFile(eid: string, fid: string) { await getApi()(`/api/experiments/${eid}/files/${fid}`,{method:'DELETE'}); if(activeExperiment.value?.id===eid && activeExperiment.value.files) activeExperiment.value.files=activeExperiment.value.files.filter(f=>f.id!==fid) }

  async function exportWord(eid: string) { const token=getToken(); const config=useRuntimeConfig(); const r=await fetch(`${config.public.apiBase}/api/experiments/${eid}/export/word`,{headers:{Authorization:`Bearer ${token}`}}); const b=await r.blob(); const url=URL.createObjectURL(b); const a=document.createElement('a'); a.href=url; a.download='experiment.doc'; a.click(); URL.revokeObjectURL(url) }

  function connectWebSocket(eid: string) { const token=getToken(); if(!token) return; disconnectWebSocket(); const config=useRuntimeConfig(); const wsUrl=config.public.apiBase.replace(/^http/,'ws'); const s=new WebSocket(`${wsUrl}/api/ws/experiments/${eid}?token=${token}`); s.onopen=()=>{wsConnected.value=true;wsReconnectAttempts.value=0}; s.onmessage=(ev)=>{try{const m=JSON.parse(ev.data);handleWs(eid,m)}catch{}}; s.onclose=()=>{wsConnected.value=false;if(wsReconnectAttempts.value<5){const d=Math.min(3000*Math.pow(2,wsReconnectAttempts.value),30000);wsReconnectAttempts.value++;setTimeout(()=>connectWebSocket(eid),d)}}; s.onerror=()=>{wsConnected.value=false}; ws.value=s }
  function disconnectWebSocket() { if(ws.value) {ws.value.onclose=null;ws.value.close();ws.value=null}; wsConnected.value=false; wsReconnectAttempts.value=0 }
  function handleWs(eid: string, m: any) { if(!activeExperiment.value||activeExperiment.value.id!==eid) return; const e=activeExperiment.value; switch(m.event) { case'step_toggled': {const s=e.steps?.find(x=>x.id===m.data.step_id); if(s) {s.completed=m.data.completed;s.completed_by_name=m.data.completed_by_name}} break; case'note_added': {if(!e.notes) e.notes=[]; e.notes.unshift(m.data.note)} break; case'comment_added': {if(!e.comments) e.comments=[]; e.comments.push(m.data.comment)} break; case'status_changed': {e.status=m.data.status} break; case'file_added': {if(!e.files) e.files=[]; e.files.unshift(m.data.file)} break } }
  function clearActiveExperiment() { disconnectWebSocket(); activeExperiment.value=null }

  return { experiments, total, page, pages, loading, projects, activeExperiment, activeExperimentLoading, wsConnected,
    fetchProjects, createProject, updateProject, deleteProject, archiveProject,
    fetchExperiments, createExperiment, updateExperiment, deleteExperiment, changeStatus,
    fetchExperiment, addStep, toggleStep, deleteStep, fetchNotes, addNote,
    addComment, updateProducts, updateAnimalsUsed, updateFigures,
    uploadFile, updateFileCategory, deleteFile, exportWord,
    connectWebSocket, disconnectWebSocket, clearActiveExperiment }
})
