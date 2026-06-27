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
  experiment_count?: number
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
  notes?: ExpNote[]
  files?: ExpFile[]
  history: HistoryEntry[]
  linked_protocol_id: string | null
  linked_protocol_name: string | null
  protocol_snapshot: ProtocolSnapshot | null
  created_by: string | null
  created_at: string
  updated_at: string
  steps?: ExpStep[]
}

export interface ProtocolSnapshot {
  id: string
  name: string
  category: string | null
  description: string | null
  steps: string | null
  reagents: string | null
  conditions: string | null
  recommended_reagents: string[]
  recommended_antibodies: string[]
  experimental_conditions: string | null
  snapshotted_at: string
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
  inventory_item_id?: string | null
  type?: string
  name: string
  reference: string
  lot: string
  supplier: string
  qty: string
  unit: string
  dilution: string
  channel: string
  conditions: string
  comment?: string
  date_expiry?: string | null
  location?: string | null
  used_at?: string | null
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
  id?: string
  cid?: string      // unique comment ID (added in Ola 4)
  text: string
  author: string
  uid: string
  time: string
  mentions: string[]
  read_by?: string[] // IDs of users who have read this comment
}

export interface HistoryEntry {
  event: string
  date: string
  author: string
  comment?: string
}

export interface InventoryBatch {
  id: string
  inventory_id: string
  lot_number: string | null
  batch_number: string | null
  quantity: number
  date_reception: string | null
  date_ouverture: string | null
  date_expiry: string | null
  conditions: string | null
  location: string | null
  status: string
  order_id: string | null
  notes: string | null
  created_at: string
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
  batches?: InventoryBatch[]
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
  genotype_status?: string
  date_unknown?: boolean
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
  // OLA-1 new fields
  recommended_reagents: string[]
  recommended_antibodies: string[]
  experimental_conditions: string | null
  linked_files: string[]
  // Computed by backend
  step_count?: number
  has_reagents?: boolean
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface ProtocolExperiment {
  id: string
  title: string
  status: string
  created_by: string | null
  created_at: string
  project_name: string | null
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
  source_type?: string | null
  inventory_item_id?: string | null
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

// ── Admin Panel Types ──────────────────────────────────────────────────────

export interface AdminStats {
  users: { total: number; active: number; suspended: number; admins: number; new_this_week: number; new_this_month: number }
  teams: { total: number; active: number; free: number; pro: number; enterprise: number }
  experiments: { total: number; created_this_week: number }
  animals: { total: number; alive: number }
  inventory: { total_items: number; low_stock: number }
  storage: { total_gb: number; by_team: { team_name: string; gb: number }[] }
  active_sessions: number
  alerts_unresolved: number
  registrations_by_week: { week: string; count: number }[]
  experiments_by_week: { week: string; count: number }[]
}

export interface AdminUser {
  id: string
  email: string
  name: string
  role: string
  lab: string | null
  team_id: string | null
  team_name: string | null
  plan: string
  is_admin: boolean
  is_active: boolean
  created_at: string
  last_seen_at: string | null
}

export interface AdminTeam {
  id: string
  name: string
  invite_code: string
  plan: string
  is_active: boolean
  members_count: number
  experiments_count: number
  storage_used: number
  storage_unit: string
  created_by_name: string | null
  last_activity_at: string | null
  created_at: string
}

export interface ServiceStatus {
  status: 'ok' | 'error' | 'unknown'
  latency_ms?: number | null
  message?: string | null
}

export interface StorageBreakdown {
  team_id: string
  team_name: string
  gb_used: number
  file_count: number
}

export interface SentryError {
  id: string
  message: string
  level: string
  timestamp: string
  count: number
}

export interface SystemHealth {
  services: {
    postgres: ServiceStatus
    redis:    ServiceStatus
    minio:    ServiceStatus
    api:      ServiceStatus
    frontend: ServiceStatus
  }
  alert_engine: {
    running:                  boolean
    last_run_at:              string | null
    last_run_error:           string | null
    last_run_alerts_created:  number
    next_run_at?:             string | null
    status:                   string
  }
  ws_connections:        number
  refresh_tokens_count:  number
  sentry_dsn_configured: boolean
  sentry_recent_errors?: any[] | null
}

export interface Announcement {
  id: string
  title: string
  message: string
  level: 'info' | 'warning' | 'critical'
  target: 'all' | 'teams'
  team_ids: string[] | null
  is_active: boolean
  expires_at: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface AuditLogEntry {
  id: string
  admin_id: string
  admin_name: string
  action: string
  target_type: string
  target_id: string | null
  detail: string | null
  ip_address: string | null
  timestamp: string
}

export interface AnnouncementCreatePayload {
  title: string
  message: string
  level: string
  target: string
  team_ids?: string[]
  expires_at?: string | null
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
