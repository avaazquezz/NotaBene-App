import { defineStore } from 'pinia'
import type { Experiment, Project, ExpStep, ExpNote, ExpFile, Comment, PaginatedResponse } from '~/types'

export const useExperimentsStore = defineStore('experiments', () => {
  const experiments = ref<Experiment[]>([]); const total = ref(0); const page = ref(1); const pages = ref(1); const loading = ref(false)
  const projects = ref<Project[]>([]); const activeExperiment = ref<Experiment | null>(null); const activeExperimentLoading = ref(false)

  function getApi() { const { $api } = useNuxtApp(); return $api as ReturnType<typeof $fetch.create> }
  function getToken(): string | null { try { return useAuthStore().accessToken } catch { return null } }

  async function fetchProjects() { const res = await getApi()<{items: Project[], total: number}>('/api/projects'); projects.value = res?.items || [] }
  async function createProject(d: Partial<Project>) { const p = await getApi()<Project>('/api/projects',{method:'POST',body:d}); projects.value.unshift(p); return p }
  async function updateProject(id: string, d: Partial<Project>) { const u = await getApi()<Project>(`/api/projects/${id}`,{method:'PATCH',body:d}); const i = projects.value.findIndex(p=>p.id===id); if(i!==-1) projects.value[i]=u; return u }
  async function deleteProject(id: string) { await getApi()(`/api/projects/${id}`,{method:'DELETE'}); projects.value=projects.value.filter(p=>p.id!==id) }
  async function fetchExperiments(params: {project_id?: string, status?: string, search?: string, page?: number, limit?: number} = {}) {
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
  async function updateStep(eid: string, sid: string, description: string) { const s = await getApi()<ExpStep>(`/api/experiments/${eid}/steps/${sid}`,{method:'PATCH',body:{description}}); if(activeExperiment.value?.id===eid && activeExperiment.value.steps) { const i=activeExperiment.value.steps.findIndex(x=>x.id===sid); if(i!==-1) activeExperiment.value.steps[i]=s } return s }

  async function fetchNotes(eid: string, nt?: string): Promise<ExpNote[]> { const q = nt?`?type=${nt}`:''; return await getApi()<ExpNote[]>(`/api/experiments/${eid}/notes${q}`) }
  async function addNote(eid: string, text: string, nt='observation') { const n = await getApi()<ExpNote>(`/api/experiments/${eid}/notes`,{method:'POST',body:{text,note_type:nt}}); if(activeExperiment.value?.id===eid) { if(!activeExperiment.value.notes) activeExperiment.value.notes=[]; if(!activeExperiment.value.notes.find(x=>x.id===n.id)) activeExperiment.value.notes.unshift(n) } return n }
  async function deleteNote(eid: string, nid: string) { await getApi()(`/api/experiments/${eid}/notes/${nid}`,{method:'DELETE'}); if(activeExperiment.value?.id===eid && activeExperiment.value.notes) activeExperiment.value.notes=activeExperiment.value.notes.filter(n=>n.id!==nid) }
  async function updateNote(eid: string, nid: string, text: string, note_type: string) { const n = await getApi()<ExpNote>(`/api/experiments/${eid}/notes/${nid}`,{method:'PATCH',body:{text,note_type}}); if(activeExperiment.value?.id===eid && activeExperiment.value.notes) { const i=activeExperiment.value.notes.findIndex(x=>x.id===nid); if(i!==-1) activeExperiment.value.notes[i]=n } return n }

  async function addComment(eid: string, text: string) { const c = await getApi()<Comment>(`/api/experiments/${eid}/comments`,{method:'POST',body:{text}}); if(activeExperiment.value?.id===eid) { if(!activeExperiment.value.comments) activeExperiment.value.comments=[]; activeExperiment.value.comments.push(c) } return c }
  async function deleteComment(eid: string, cid: string) { await getApi()(`/api/experiments/${eid}/comments/${cid}`,{method:'DELETE'}); if(activeExperiment.value?.id===eid && activeExperiment.value.comments) activeExperiment.value.comments=activeExperiment.value.comments.filter(c=>c.id!==cid) }
  async function markAllCommentsRead(expId: string): Promise<void> {
    const api = getApi()
    await api(`/api/experiments/${expId}/comments/read-all`, { method: 'POST' })
    // Update local state: add currentUserId to read_by of all comments
    if (activeExperiment.value?.id === expId && activeExperiment.value.comments) {
      const userId = useAuthStore().user?.id
      if (userId) {
        activeExperiment.value.comments = activeExperiment.value.comments.map(c => ({
          ...c,
          read_by: c.read_by ? (c.read_by.includes(userId) ? c.read_by : [...c.read_by, userId]) : [userId]
        }))
      }
    }
  }

  async function updateProducts(eid: string, products: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/products`,{method:'PUT',body:{products}}); if(activeExperiment.value?.id===eid) activeExperiment.value.products_used=r.products_used }
  async function updateAnimalsUsed(eid: string, animals: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/animals`,{method:'PUT',body:{animals}}); if(activeExperiment.value?.id===eid) activeExperiment.value.animals_used=r.animals_used }
  async function updateFigures(eid: string, figures: any[]) { const r = await getApi()<any>(`/api/experiments/${eid}/figures`,{method:'PUT',body:{figures}}); if(activeExperiment.value?.id===eid) activeExperiment.value.figures=r.figures }

  async function uploadFile(eid: string, file: File): Promise<ExpFile> { const f = new FormData(); f.append('file',file); f.append('exp_id',eid); const r = await getApi()<ExpFile>('/api/files/upload',{method:'POST',body:f}); if(activeExperiment.value?.id===eid) { if(!activeExperiment.value.files) activeExperiment.value.files=[]; activeExperiment.value.files.unshift(r) } return r }
  async function deleteFile(eid: string, fid: string) { await getApi()(`/api/files/${fid}`,{method:'DELETE'}); if(activeExperiment.value?.id===eid && activeExperiment.value.files) activeExperiment.value.files=activeExperiment.value.files.filter(f=>f.id!==fid) }

  async function exportWord(eid: string) { const token=getToken(); const config=useRuntimeConfig(); const r=await fetch(`${config.public.apiBase}/api/experiments/${eid}/export/word`,{headers:{Authorization:`Bearer ${token}`}}); const b=await r.blob(); const url=URL.createObjectURL(b); const a=document.createElement('a'); a.href=url; a.download='experiment.doc'; a.click(); URL.revokeObjectURL(url) }

  async function moveExperiment(expId: string, projectId: string | null): Promise<void> {
    const proj = projectId ? projects.value.find((p: any) => p.id === projectId) : null
    await getApi()(`/api/experiments/${expId}/project`, {
      method: 'PATCH',
      body: { project_id: projectId },
    })
    // Update local state optimistically
    const exp = experiments.value.find((e: any) => e.id === expId)
    if (exp) {
      exp.project_id = projectId ?? null
      exp.project_name = proj?.name ?? ''
    }
    // Refresh project counts
    await fetchProjects()
  }

  // ── WebSocket event handler (Branch 13) — called by useWebSocket composable ─
  function handleWsEvent(data: any) {
    if (!activeExperiment.value) return
    const e = activeExperiment.value
    switch (data.event) {
      case 'step_toggled': {
        const s = e.steps?.find(x => x.id === data.data.step_id)
        if (s) {
          s.completed = data.data.completed
          s.completed_by_name = data.data.completed_by_name
        }
        break
      }
      case 'note_added': {
        if (!e.notes) e.notes = []
        if (!e.notes.find(n => n.id === data.data.id)) e.notes.unshift(data.data)
        break
      }
      case 'comment_added': {
        if (!e.comments) e.comments = []
        if (!e.comments.find((c: any) => c.cid === data.data.cid)) e.comments.push(data.data)
        break
      }
      case 'status_changed': {
        e.status = data.data.status
        break
      }
      case 'file_added': {
        if (!e.files) e.files = []
        if (!e.files.find(f => f.id === data.data.id)) e.files.unshift(data.data)
        break
      }
    }
  }

  function clearActiveExperiment() {
    activeExperiment.value = null
  }

  return {
    experiments, total, page, pages, loading,
    projects, activeExperiment, activeExperimentLoading,
    fetchProjects, createProject, updateProject, deleteProject,
    fetchExperiments, createExperiment, updateExperiment, deleteExperiment, changeStatus,
    fetchExperiment, addStep, toggleStep, deleteStep, updateStep,
    fetchNotes, addNote, deleteNote, updateNote,
    addComment, deleteComment, markAllCommentsRead, updateProducts, updateAnimalsUsed, updateFigures,
    uploadFile, deleteFile,
    handleWsEvent, clearActiveExperiment,
    moveExperiment,
  }
})
