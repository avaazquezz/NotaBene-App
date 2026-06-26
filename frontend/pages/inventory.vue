<script setup lang="ts">
import type { InventoryItem, Order } from '~/types'
const { t } = useI18n(); const { fmtDate } = useI18nDate(); const store = useInventoryStore()
useHead({ title: () => `${t('nav_inventory')} — NotaBene` })
const toast = useToast(); const { confirm: confirmDialog } = useConfirm()
const activeTab = ref<'stock'|'orders'|'alerts'>('stock')
const showInvModal = ref(false); const showImportWizard = ref(false); const showOrderModal = ref(false)
const showReceiveModal = ref(false); const showAddLotModal = ref(false)
const editItem = ref<InventoryItem|null>(null); const editOrder = ref<Order|null>(null)
const selectedOrder = ref<Order|null>(null); const lotTarget = ref<InventoryItem|null>(null)
const lotForm = reactive({ quantity_to_add:0, lot:'', batch:'', date_reception:'', date_ouverture:'', date_expiry:'' })
const lotSubmitting = ref(false); const lotError = ref('')
const orderStatusFilter = ref<string|null>(null)
const invForSelect = ref<{id:string;name:string}[]>([])
async function loadData(){await store.fetchItems();invForSelect.value=store.items.map(i=>({id:i.id,name:i.name}))}
async function loadOrders(){await store.fetchOrders()}
async function loadAlerts(){await store.fetchAlerts()}
watch(activeTab,tab=>{if(tab==='stock')loadData();else if(tab==='orders')loadOrders();else if(tab==='alerts')loadAlerts()})
let searchTimer:ReturnType<typeof setTimeout>|null=null
watch(()=>store.invFilters.search,()=>{if(searchTimer)clearTimeout(searchTimer);searchTimer=setTimeout(()=>store.fetchItems(1),300)})
watch(()=>store.invFilters.category,()=>store.fetchItems(1))
watch(()=>store.invFilters.status,()=>store.fetchItems(1))
watch(()=>store.invFilters.showExhausted,()=>store.fetchItems(1))
const categories=computed(()=>{const cats=new Set<string>();for(const i of store.items){if(i.category)cats.add(i.category)};return[...cats].sort()})
function statusVariant(s:string){switch(s){case'Neuf':return'green';case'Ouvert':return'orange';case'Proche p\u00e9remption':return'yellow';case'Expir\u00e9':return'red';default:return'grey'}}
function orderStatusVariant(s:string){switch(s){case'recu':return'green';case'en_cours':return'blue';case'a_commander':return'grey';case'retard':return'red';case'annule':return'red';default:return'grey'}}
function statusLabel(s:string){const m:Record<string,string>={Neuf:t('inv_status_new'),Ouvert:t('inv_status_open'),'Proche p\u00e9remption':t('inv_status_near_expiry'),'Expir\u00e9':t('inv_status_expired')};return m[s]||s}
function orderStatusLabel(s:string){const m:Record<string,string>={a_commander:t('order_status_to_order'),en_cours:t('order_status_in_progress'),recu:t('order_status_received'),retard:t('order_status_delayed'),annule:t('order_status_cancelled')};return m[s]||s}
function formatDate(d:string|null){return fmtDate(d,{day:'2-digit',month:'short',year:'numeric'})}
function expiryColor(e:string|null){if(!e)return'';const d=new Date(e),n=new Date();const diff=(d.getTime()-n.getTime())/(86400000);if(diff<0)return'expiry-expired';if(diff<=30)return'expiry-soon';return'expiry-ok'}
function onAddItem(){editItem.value=null;showInvModal.value=true}
function onEditItem(i:InventoryItem){editItem.value=i;showInvModal.value=true}
async function onDeleteItem(i:InventoryItem){const ok=await confirmDialog({title:t('inv_delete_title'),message:t('inv_delete_confirm',{name:i.name}),confirmLabel:t('general_delete'),cancelLabel:t('general_cancel'),variant:'danger'});if(!ok)return;try{await store.deleteItem(i.id);toast.success(t('inv_deleted',{name:i.name}))}catch(e:any){toast.error(e?.data?.detail||t('inv_error_generic'))}}
function onAddLot(i:InventoryItem){lotTarget.value=i;lotForm.quantity_to_add=0;lotForm.lot=i.lot||'';lotForm.batch=i.batch||'';lotForm.date_reception='';lotForm.date_ouverture='';lotForm.date_expiry='';lotError.value='';showAddLotModal.value=true}
async function onSubmitLot(){if(!lotTarget.value)return;lotSubmitting.value=true;lotError.value='';try{await store.addLot(lotTarget.value.id,{quantity_to_add:lotForm.quantity_to_add,lot:lotForm.lot||null,batch:lotForm.batch||null,date_reception:lotForm.date_reception||null,date_ouverture:lotForm.date_ouverture||null,date_expiry:lotForm.date_expiry||null});showAddLotModal.value=false;toast.success(t('inv_lot_added'))}catch(e:any){lotError.value=e?.data?.detail||t('inv_error_generic')}finally{lotSubmitting.value=false}}
function onCreateOrder(){editOrder.value=null;showOrderModal.value=true}
function onEditOrder(o:Order){editOrder.value=o;showOrderModal.value=true}
async function onDeleteOrder(o:Order){const ok=await confirmDialog({title:t('inv_order_delete_title'),message:t('inv_order_delete_confirm',{name:o.product_name}),confirmLabel:t('general_delete'),cancelLabel:t('general_cancel'),variant:'danger'});if(!ok)return;try{await store.deleteOrder(o.id);toast.success(t('inv_order_deleted'))}catch(e:any){toast.error(e?.data?.detail||t('inv_error_generic'))}}
function onReceiveOrder(o:Order){selectedOrder.value=o;showReceiveModal.value=true}
function onImportDone(r:{imported:number;skipped:number;errors:string[]}){toast.success(t('inv_import_done',{imported:r.imported})+(r.skipped>0?t('inv_import_done_skipped',{skipped:r.skipped}):''));loadData()}
function alertPriority(i:InventoryItem):{emoji:string;label:string}{if(i.quantity===0)return{emoji:'\ud83d\udce6',label:t('inv_alert_out_of_stock')};if(i.status==='Expir\u00e9')return{emoji:'\ud83d\udeab',label:t('inv_alert_expired')};if(i.status==='Proche p\u00e9remption')return{emoji:'\u23f0',label:t('inv_alert_soon_expiry')};return{emoji:'\u26a0\ufe0f',label:t('inv_alert_low')}}
// Mapa item_id → count de pedidos pendientes (no recibidos ni cancelados)
const pendingOrdersByItem = computed(() => {
  const map: Record<string, number> = {}
  for (const order of store.orders) {
    if (order.inventory_id && order.status !== 'recu' && order.status !== 'annule') {
      map[order.inventory_id] = (map[order.inventory_id] || 0) + 1
    }
  }
  return map
})
const today = new Date()
today.setHours(0, 0, 0, 0)

function itemAlertBadges(item: InventoryItem): string[] {
  const badges: string[] = []
  if (item.date_expiry) {
    const exp = new Date(item.date_expiry)
    if (exp < today) {
      badges.push('expired')
    } else {
      const soon = new Date(today)
      soon.setDate(soon.getDate() + 30)
      if (exp <= soon) badges.push('expiring')
    }
  }
  if (item.quantity <= 0) {
    badges.push('out_of_stock')
  } else if (item.threshold != null && item.threshold > 0 && item.quantity <= item.threshold) {
    badges.push('low_stock')
  }
  if (!item.reference) badges.push('no_ref')
  return badges
}

function alertBadgeLabel(badge: string): string {
  const m: Record<string, string> = {
    expired:      t('inv_badge_expired'),
    expiring:     t('inv_badge_expiring'),
    out_of_stock: t('inv_badge_out_of_stock'),
    low_stock:    t('inv_badge_low_stock'),
    no_ref:       t('inv_badge_no_ref'),
  }
  return m[badge] ?? badge
}

onMounted(()=>{loadData();loadOrders()})
</script>
<template>
<div class="page">
<div class="page-header"><div><div class="page-title">{{ t('nav_inventory') }}</div><div class="page-subtitle">{{ t('inv_subtitle') }}</div></div><div class="header-actions"><button v-if="activeTab==='stock'" class="btn btn-blue" @click="onAddItem">+ {{ t('inv_add_item') }}</button><button v-if="activeTab==='stock'" class="btn btn-ghost" @click="showImportWizard=true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" width="14" height="14"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg> {{ t('inv_import') }}</button><button v-if="activeTab==='orders'" class="btn btn-blue" @click="onCreateOrder">+ {{ t('order_add') }}</button></div></div>
<div class="tab-bar"><button v-for="tab in [{key:'stock'as const,label:t('inv_tab_stock'),count:store.total},{key:'orders'as const,label:t('inv_tab_orders'),count:store.totalOrders},{key:'alerts'as const,label:t('inv_tab_alerts'),count:store.alerts.length}]" :key="tab.key" :class="['tab-btn',{active:activeTab===tab.key}]" @click="activeTab=tab.key">{{ tab.label }}<span v-if="tab.count>0" class="tab-badge">{{ tab.count }}</span></button></div>
<div v-if="activeTab==='stock'" class="tab-content">
<div class="filters-row"><div class="search-box"><input v-model="store.invFilters.search" type="text" class="search-input" :placeholder="t('inv_search_placeholder')" /></div><select v-model="store.invFilters.category" class="filter-select"><option value="">{{ t('inv_all_categories') }}</option><option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option></select><select v-model="store.invFilters.status" class="filter-select"><option value="">{{ t('inv_all_statuses') }}</option><option value="Neuf">{{ t('inv_status_new') }}</option><option value="Ouvert">{{ t('inv_status_open') }}</option><option value="Proche péremption">{{ t('inv_status_near_expiry') }}</option><option value="Expiré">{{ t('inv_status_expired') }}</option></select><label class="checkbox-label"><input v-model="store.invFilters.showExhausted" type="checkbox" />{{ t('inv_show_exhausted') }}</label></div>
<div v-if="store.loading" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.items.length===0" icon="inventory" :message="t('inv_empty')" :description="t('inv_empty_add')" />
<div v-else class="table-card"><table class="table"><thead><tr><th>{{ t('inv_col_name') }}</th><th>{{ t('inv_col_cat') }}</th><th>{{ t('inv_col_supplier') }}</th><th>{{ t('inv_col_ref') }}</th><th>{{ t('inv_col_qty') }}</th><th>{{ t('inv_col_status') }}</th><th>{{ t('inv_col_expiry') }}</th><th>{{ t('inv_col_loc') }}</th><th></th></tr></thead><tbody><tr v-for="item in store.items" :key="item.id"><td><div class="item-name-cell"><div class="cell-name">{{ item.name }}</div><span v-if="pendingOrdersByItem[item.id]" class="pending-order-badge">📦 {{ t('inv_pending_order') }}</span><span v-for="badge in itemAlertBadges(item)" :key="badge" class="alert-badge" :class="`alert-badge--${badge}`">{{ alertBadgeLabel(badge) }}</span></div><div v-if="item.conditions" class="cell-sub">{{ item.conditions }}</div></td><td><AppBadge v-if="item.category" variant="purple">{{ item.category }}</AppBadge></td><td class="cell-muted">{{ item.supplier||'—' }}</td><td><span>{{ item.reference||'—' }}</span><span v-if="item.lot" class="lot-badge">{{ item.lot }}</span></td><td><span :class="['qty-badge',item.quantity<=0?'qty-zero':item.quantity<=item.threshold?'qty-low':'qty-ok']">{{ item.quantity }} {{ item.unit||'' }}</span></td><td><AppBadge :variant="statusVariant(item.status)">{{ statusLabel(item.status) }}</AppBadge></td><td><span :class="['expiry-text',expiryColor(item.date_expiry)]">{{ formatDate(item.date_expiry) }}</span></td><td class="cell-muted">{{ item.location||'—' }}</td><td><div class="cell-actions"><button class="action-btn" @click="onEditItem(item)">✏️</button><button class="action-btn" @click="onAddLot(item)">📦</button><button class="action-btn action-danger" @click="onDeleteItem(item)">🗑</button></div></td></tr></tbody></table></div>
<div v-if="store.pages>1" class="pagination"><button class="page-btn" :disabled="store.page<=1" @click="store.fetchItems(store.page-1)">←</button><span class="page-info">{{ store.page }}/{{ store.pages }}</span><button class="page-btn" :disabled="store.page>=store.pages" @click="store.fetchItems(store.page+1)">→</button></div>
</div>
<div v-if="activeTab==='orders'" class="tab-content">
<div class="filters-row"><div class="search-box"><input v-model="store.orderFilters.search" type="text" class="search-input" :placeholder="t('inv_search_placeholder')" @input="store.fetchOrders(1)" /></div><select v-model="orderStatusFilter" class="filter-select" @change="store.orderFilters.status=orderStatusFilter;store.fetchOrders(1)"><option value="">{{ t('inv_all_statuses') }}</option><option value="a_commander">{{ t('order_status_to_order') }}</option><option value="en_cours">{{ t('order_status_in_progress') }}</option><option value="recu">{{ t('order_status_received') }}</option><option value="retard">{{ t('order_status_delayed') }}</option><option value="annule">{{ t('order_status_cancelled') }}</option></select></div>
<div v-if="store.loadingOrders" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.orders.length===0" icon="inventory" :message="t('order_empty')" :description="t('order_empty_add')" />
<div v-else class="table-card"><table class="table"><thead><tr><th>{{ t('order_product_name') }}</th><th>{{ t('order_supplier') }}</th><th>{{ t('inv_col_qty') }}</th><th>{{ t('order_responsible') }}</th><th>{{ t('order_date') }}</th><th>{{ t('order_delivery_date') }}</th><th>{{ t('inv_col_status') }}</th><th></th></tr></thead><tbody><tr v-for="order in store.orders" :key="order.id"><td><div class="cell-name">{{ order.product_name }}</div><div class="cell-sub">{{ order.reference||'' }}</div></td><td class="cell-muted">{{ order.supplier||'—' }}</td><td>{{ order.quantity }} {{ order.unit||'' }}</td><td class="cell-muted">{{ order.responsible||'—' }}</td><td>{{ formatDate(order.order_date) }}</td><td>{{ formatDate(order.delivery_date) }}</td><td><AppBadge :variant="orderStatusVariant(order.status)">{{ orderStatusLabel(order.status) }}</AppBadge></td><td><div class="cell-actions"><button class="action-btn" @click="onEditOrder(order)">✏️</button><button v-if="order.status!=='recu'&&order.status!=='annule'" class="action-btn action-receive" @click="onReceiveOrder(order)">✅</button><button class="action-btn action-danger" @click="onDeleteOrder(order)">🗑</button></div></td></tr></tbody></table></div>
<div v-if="store.orderPages>1" class="pagination"><button class="page-btn" :disabled="store.ordersPage<=1" @click="store.fetchOrders(store.ordersPage-1)">←</button><span class="page-info">{{ store.ordersPage }}/{{ store.orderPages }}</span><button class="page-btn" :disabled="store.ordersPage>=store.orderPages" @click="store.fetchOrders(store.ordersPage+1)">→</button></div>
</div>
<div v-if="activeTab==='alerts'" class="tab-content">
<div v-if="store.loadingAlerts" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.alerts.length===0" icon="alerts" :message="t('inv_no_alerts')" :description="t('inv_no_alerts_desc')" />
<div v-else class="alerts-grid"><div v-for="item in store.alerts" :key="item.id" class="alert-card"><div class="alert-header"><span class="alert-emoji">{{ alertPriority(item).emoji }}</span><span class="alert-priority">{{ alertPriority(item).label }}</span><AppBadge variant="purple">{{ item.name }}</AppBadge></div><div class="alert-body"><div class="alert-meta"><span>Qte: <strong>{{ item.quantity }}</strong></span><span v-if="item.date_expiry">Exp: {{ formatDate(item.date_expiry) }}</span></div></div><div class="alert-footer"><AppBadge :variant="statusVariant(item.status)">{{ statusLabel(item.status) }}</AppBadge><button class="btn btn-sm btn-blue" @click="activeTab='stock'">{{ t('inv_view_item') }}</button></div></div></div>
</div>
<InvModal :open="showInvModal" :edit-item="editItem" @close="showInvModal=false" @saved="loadData()" />
<InvImportWizard :open="showImportWizard" @close="showImportWizard=false" @imported="onImportDone" />
<OrderModal :open="showOrderModal" :edit-order="editOrder" :inv-items="invForSelect" @close="showOrderModal=false" @saved="loadOrders()" />
<OrderReceiveModal :open="showReceiveModal" :order="selectedOrder" @close="showReceiveModal=false" @received="loadOrders();loadData()" />
<AppModal :open="showAddLotModal" :title="t('inv_lot_title')+(lotTarget?' — '+lotTarget.name:'')" width="480px" @close="showAddLotModal=false">
<form @submit.prevent="onSubmitLot" class="lot-form"><div class="form-grid"><div class="form-group"><label>{{ t('inv_lot_qty_add') }}</label><input v-model.number="lotForm.quantity_to_add" type="number" min="0" class="input" /></div><div class="form-group"><label>{{ t('inv_lot') }}</label><input v-model="lotForm.lot" type="text" class="input" /></div><div class="form-group"><label>Batch</label><input v-model="lotForm.batch" type="text" class="input" /></div><div class="form-group"><label>{{ t('inv_date_reception') }}</label><input v-model="lotForm.date_reception" type="date" class="input" /></div><div class="form-group"><label>{{ t('inv_date_ouverture') }}</label><input v-model="lotForm.date_ouverture" type="date" class="input" /></div><div class="form-group"><label>{{ t('inv_date_expiry') }}</label><input v-model="lotForm.date_expiry" type="date" class="input" /></div></div><div v-if="lotError" class="form-error">{{ lotError }}</div></form>
<template #footer><button class="btn btn-ghost" @click="showAddLotModal=false">{{ t('general_cancel') }}</button><button class="btn btn-blue" :disabled="lotSubmitting" @click="onSubmitLot">{{ lotSubmitting?t('general_loading'):t('inv_lot_add_btn') }}</button></template>
</AppModal>
</div>
</template>
<style scoped>
.tab-bar{display:flex;gap:0;margin-bottom:20px;border-bottom:2px solid var(--border)}
.tab-btn{flex:none;background:transparent;border:none;border-bottom:2px solid transparent;margin-bottom:-2px;color:var(--text2);padding:10px 20px;font-size:13.5px;font-weight:600;cursor:pointer;transition:color .15s,border-color .15s;display:flex;align-items:center;gap:8px;font-family:inherit;white-space:nowrap}
.tab-btn:hover{color:var(--text)}
.tab-btn.active{color:var(--cyan);border-bottom-color:var(--cyan)}
.tab-badge{background:var(--cyan-dim);color:var(--cyan);padding:1px 7px;border-radius:10px;font-size:11px;font-weight:700}
.filters-row{display:flex;gap:10px;align-items:center;margin-bottom:18px;flex-wrap:wrap}
.search-box{display:flex;align-items:center;gap:8px;background:var(--surface2);border:1.5px solid var(--border2);border-radius:8px;padding:8px 14px;flex:1;min-width:220px;transition:border-color .15s}
.search-box:focus-within{border-color:var(--cyan);box-shadow:0 0 0 3px var(--cyan-soft)}
.search-input{background:none;border:none;color:var(--text);font-size:13px;flex:1;outline:none;font-family:inherit}
.search-input::placeholder{color:var(--muted)}
.filter-select{background:var(--surface2);border:1.5px solid var(--border2);border-radius:8px;color:var(--text);padding:7px 12px;font-size:13px;font-family:inherit;cursor:pointer;transition:border-color .15s}
.filter-select:hover{border-color:var(--border3)}
.checkbox-label{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--text2);cursor:pointer;white-space:nowrap}
.header-actions{display:flex;gap:8px}
.cell-name{font-weight:600}.cell-sub{color:var(--text2);font-size:11px;margin-top:2px}.cell-muted{color:var(--text2)}
.lot-badge{display:inline-block;background:var(--cyan-dim);color:var(--cyan);font-family:monospace;font-size:11px;padding:1px 6px;border-radius:3px;margin-left:6px}
.qty-badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:12px;font-weight:700}
.qty-ok{background:var(--green-l);color:var(--green)}.qty-low{background:var(--red-l);color:var(--red)}.qty-zero{background:var(--red-l);color:var(--red);opacity:.7}
.expiry-text{font-size:12px}.expiry-soon{color:var(--orange);font-weight:700}.expiry-expired{color:var(--red);font-weight:700}.expiry-ok{color:var(--text2)}
.cell-actions{display:flex;gap:4px}
.action-btn{background:transparent;border:1px solid var(--border);border-radius:4px;padding:4px 8px;font-size:14px;cursor:pointer;transition:.15s}
.action-btn:hover{border-color:var(--cyan)}.action-danger:hover{border-color:var(--red);color:var(--red)}.action-receive:hover{border-color:var(--green);color:var(--green)}
.loading-state{text-align:center;padding:40px;color:var(--text2)}
.pagination{display:flex;align-items:center;justify-content:center;gap:12px;margin-top:16px}
.page-btn{background:var(--surface);border:1px solid var(--border);border-radius:6px;color:var(--text2);padding:6px 12px;cursor:pointer;font-size:13px;font-family:inherit;transition:.15s}
.page-btn:hover:not(:disabled){border-color:var(--cyan);color:var(--cyan)}.page-btn:disabled{opacity:.3;cursor:not-allowed}
.page-info{font-size:12px;color:var(--text2)}
.alerts-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:12px}
.alert-card{background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:14px;display:flex;flex-direction:column;gap:10px}
.alert-header{display:flex;align-items:center;gap:8px}.alert-emoji{font-size:20px}.alert-priority{font-size:12px;font-weight:700;color:var(--text2);flex:1}
.alert-body{font-size:13px}.alert-meta{display:flex;flex-wrap:wrap;gap:12px;color:var(--text2);font-size:12px}
.alert-footer{display:flex;align-items:center;gap:8px;padding-top:4px}.alert-loc{color:var(--text2);font-size:11px}
.lot-form{padding:0}.form-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.form-group{display:flex;flex-direction:column;gap:5px}
.form-group label{font-size:12px;color:var(--text2);font-weight:600;text-transform:uppercase;letter-spacing:.5px}
.input{background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:8px 10px;color:var(--text);font-size:13px;font-family:inherit;transition:border-color .15s}
.input:focus{outline:none;border-color:var(--cyan)}.form-error{margin-top:12px;padding:8px 12px;background:var(--red-l);color:var(--red);border-radius:6px;font-size:12px}

.item-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.pending-order-badge {
  font-size: 10px;
  background: rgba(6,182,212,0.12);
  color: var(--cyan, #06b6d4);
  padding: 1px 6px;
  border-radius: 4px;
  white-space: nowrap;
}

.alert-badge {
  font-size: 9px;
  padding: 1px 5px;
  border-radius: 3px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  white-space: nowrap;
}
.alert-badge--expired       { background: rgba(239,68,68,0.15); color: #ef4444; }
.alert-badge--expiring      { background: rgba(245,158,11,0.15); color: #f59e0b; }
.alert-badge--out_of_stock  { background: rgba(239,68,68,0.15); color: #ef4444; }
.alert-badge--low_stock     { background: rgba(245,158,11,0.15); color: #f59e0b; }
.alert-badge--no_ref        { background: rgba(156,163,175,0.15); color: #6b7280; }

/* ── Mobile: tabla → cards ── */
@media (max-width: 768px) {
  .filters-row { flex-direction: column; align-items: stretch; }
  .search-box { min-width: 0; }

  /* Stock table as cards */
  .tab-content .table-card { overflow: visible; background: transparent; border: none; box-shadow: none; }
  .tab-content .table { display: block; min-width: 0; }
  .tab-content .table thead { display: none; }
  .tab-content .table tbody { display: flex; flex-direction: column; gap: 8px; }
  .tab-content .table tbody tr {
    display: block;
    background: var(--surface2);
    border: 1px solid var(--border2);
    border-radius: 12px;
    padding: 14px;
    transition: border-color .15s;
  }
  .tab-content .table tbody tr:hover { border-color: var(--border3); }
  .tab-content .table tbody td {
    display: none;
    border: none; padding: 0;
  }
  /* Stock: Name(1) Category(2) Qty(5) Status(6) Expiry(7) Actions(9) */
  .tab-content .table tbody td:nth-child(1) { display: block; padding-bottom: 8px; }
  .tab-content .table tbody td:nth-child(2),
  .tab-content .table tbody td:nth-child(5),
  .tab-content .table tbody td:nth-child(6) { display: inline-block; margin-right: 6px; vertical-align: middle; }
  .tab-content .table tbody td:nth-child(7) { display: block; margin-top: 6px; font-size: 12px; }
  .tab-content .table tbody td:last-child {
    display: block; margin-top: 10px; padding-top: 10px;
    border-top: 1px solid var(--border);
  }
  /* Orders: Product(1) Qty(3) Status(7) Actions(8) */
  /* Override: hide 2,4,5,6 — already hidden. Show 3 for orders */
  .tab-content .table tbody td:nth-child(3) { display: inline-block; margin-right: 6px; vertical-align: middle; }

  .alerts-grid { grid-template-columns: 1fr; }
  .tab-bar { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
  .tab-bar::-webkit-scrollbar { display: none; }
}
</style>
