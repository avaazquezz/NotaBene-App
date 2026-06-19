// ─────────────────────────────────────────────────────────────────────────────
// NotaBene — TypeScript Interfaces
// ─────────────────────────────────────────────────────────────────────────────

export interface User {
  id: string
  email: string
  name: string
  role: string
  lab: string | null
  team_id: string | null
  is_admin: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface AuthResponse {
  access_token: string
  refresh_token: string
  token_type: string
  user: User
}

export interface LoginPayload {
  email: string
  password: string
}

export interface RegisterPayload {
  email: string
  password: string
  name: string
  role: string
  lab: string
}

export interface UpdateProfilePayload {
  name?: string
  lab?: string
  role?: string
}

export interface Team {
  id: string
  name: string
  invite_code: string
  created_by: string | null
  access_grants: Record<string, string[]>
  plan: string
  is_active: boolean
  last_activity_at: string | null
  created_at: string
}

export interface TeamMember {
  id: string
  name: string
  email: string
  role: string
  lab: string | null
  permissions: MemberPermissions
  joined_at?: string
}

export interface MemberPermissions {
  experiments: boolean
  inventory: boolean
  animals: boolean
  protocols: boolean
  alerts: boolean
}

export interface Project {
  id: string
  team_id: string
  name: string
  description: string | null
  status: string
  tags: string[]
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface Experiment {
  id: string
  team_id: string
  project_id: string | null
  project_name: string | null
  title: string
  type: string | null
  goal: string | null
  readout: string | null
  description: string | null
  protocol_text: string | null
  status: string
  tags: string[]
  antibodies: Antibody[]
  products_used: Product[]
  animals_used: AnimalUsed[]
  photos: Photo[]
  figures: Figure[]
  comments: Comment[]
  history: HistoryEntry[]
  linked_protocol_id: string | null
  linked_protocol_name: string | null
  created_by: string | null
  created_at: string
  updated_at: string
  steps?: ExpStep[]
}

export interface ExpStep {
  id: string
  exp_id: string
  step_order: number
  description: string
  completed: boolean
  completed_by?: string | null
  completed_by_name?: string | null
  completed_at?: string | null
}

export interface ExpNote {
  id: string
  exp_id: string
  author_id: string | null
  author_name: string
  text: string
  note_type: string
  created_at: string
}

export interface ExpFile {
  id: string
  exp_id: string
  filename: string
  minio_key: string
  category: string
  size_bytes: number | null
  content_type: string | null
  uploaded_by: string | null
  created_at: string
}

export interface Antibody {
  type: string
  name: string
  supplier: string
  species: string
  dilution: string
  channel: string
  conditions: string
}

export interface Product {
  id?: string
  name: string
  reference: string
  lot: string
  supplier: string
  qty: string
  unit: string
  dilution: string
  channel: string
  conditions: string
  date_expiry?: string | null
}

export interface AnimalUsed {
  id?: string
  animal_id: string | null
  sex?: string | null
  genotype?: string | null
  colony?: string | null
  cage?: string | null
  role: string
  use_date: string
  note: string
}

export interface Photo {
  minio_key: string
  caption: string
  time: string
  uid: string
}

export interface Figure {
  title: string
  legend: string
  layout: string
  images: FigureImage[]
}

export interface FigureImage {
  minio_key: string
  label: string
}

export interface Comment {
  text: string
  author: string
  uid: string
  time: string
  mentions: string[]
}

export interface HistoryEntry {
  event: string
  date: string
  author: string
  comment?: string
}

export interface InventoryItem {
  id: string
  team_id: string
  name: string
  category: string | null
  supplier: string | null
  reference: string | null
  quantity: number
  unit: string | null
  threshold: number
  location: string | null
  lot: string | null
  batch: string | null
  conditions: string | null
  date_reception: string | null
  date_ouverture: string | null
  date_expiry: string | null
  status: string
  notes: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface Order {
  id: string
  team_id: string
  inventory_id: string | null
  product_name: string | null
  supplier: string | null
  reference: string | null
  quantity: number
  unit: string | null
  unit_price: number | null
  status: string
  urgency: string | null
  responsible: string | null
  order_date: string | null
  delivery_date: string | null
  received_at: string | null
  link: string | null
  notes: string | null
  created_by: string | null
  created_at: string
}

export interface Animal {
  id: string
  team_id: string
  animal_id: string | null
  tmp_id: string | null
  species: string
  sex: string | null
  genotype: string | null
  lineage: string | null
  colony: string | null
  generation: string | null
  cage: string | null
  father: string | null
  mother: string | null
  father_animal_id: string | null
  mother_animal_id: string | null
  litter_id: string | null
  dob_approx: boolean
  birth_date: string | null
  entry_date: string | null
  status: string
  tracking_status: string
  usage: string | null
  project: string | null
  notes: string | null
  team_notes: AnimalNote[]
  history: HistoryEntry[]
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface AnimalNote {
  time: string
  author: string
  uid: string
  level: string
  text: string
  status: string
}

export interface Protocol {
  id: string
  team_id: string
  name: string
  category: string | null
  description: string | null
  steps: string | null
  tags: string[]
  reagents: string | null
  conditions: string | null
  archived: boolean
  usage_count: number
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface Alert {
  id: string
  team_id: string
  title: string | null
  message: string
  level: 'info' | 'warning' | 'critical'
  priority: 'low' | 'medium' | 'high' | 'critical'
  category: string | null
  source: string | null
  destinations: string[]
  type: 'auto' | 'manual'
  alert_key: string | null
  mentions: string[]
  resolved: boolean
  resolved_at: string | null
  resolved_by: string | null
  deadline: string | null
  created_by: string | null
  created_at: string
}

export interface AlertStats {
  total: number
  unresolved: number
  critical: number
  warning: number
  info: number
  auto: number
  manual: number
  mentions: number
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  pages: number
  limit: number
}

export interface ApiError {
  detail: string
}

export type NavItemKey = 'dashboard' | 'experiments' | 'inventory' | 'animals' | 'protocols' | 'team' | 'alerts' | 'settings'

export interface NavItem {
  key: NavItemKey
  icon: string
  label: string
  badge?: number
}
