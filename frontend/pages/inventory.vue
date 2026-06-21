<script setup lang="ts">
import type { InventoryItem, Order } from '~/types'
const { t, locale } = useI18n(); const store = useInventoryStore()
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
function orderStatusLabel(s:string){const m:Record<string,string>={a_commander:'\u00c0 commander',en_cours:'En cours',recu:'Re\u00e7u',retard:'Retard\u00e9',annule:'Annul\u00e9'};return m[s]||s}
function formatDate(d:string|null){if(!d)return'\u2014';return new Date(d).toLocaleDateString(locale.value==='fr'?'fr-FR':'en-US')}
function expiryColor(e:string|null){if(!e)return'';const d=new Date(e),n=new Date();const diff=(d.getTime()-n.getTime())/(86400000);if(diff<0)return'expiry-expired';if(diff<=30)return'expiry-soon';return'expiry-ok'}
function onAddItem(){editItem.value=null;showInvModal.value=true}
function onEditItem(i:InventoryItem){editItem.value=i;showInvModal.value=true}
async function onDeleteItem(i:InventoryItem){const ok=await confirmDialog({title:'Supprimer l\'article',message:`Supprimer "${i.name}" ? Cette action est irréversible.`,confirmLabel:'Supprimer',cancelLabel:'Annuler',variant:'danger'});if(!ok)return;try{await store.deleteItem(i.id);toast.success(`"${i.name}" supprimé`)}catch(e:any){toast.error(e?.data?.detail||t('inv_error_generic'))}}
function onAddLot(i:InventoryItem){lotTarget.value=i;lotForm.quantity_to_add=0;lotForm.lot=i.lot||'';lotForm.batch=i.batch||'';lotForm.date_reception='';lotForm.date_ouverture='';lotForm.date_expiry='';lotError.value='';showAddLotModal.value=true}
async function onSubmitLot(){if(!lotTarget.value)return;lotSubmitting.value=true;lotError.value='';try{await store.addLot(lotTarget.value.id,{quantity_to_add:lotForm.quantity_to_add,lot:lotForm.lot||null,batch:lotForm.batch||null,date_reception:lotForm.date_reception||null,date_ouverture:lotForm.date_ouverture||null,date_expiry:lotForm.date_expiry||null});showAddLotModal.value=false;toast.success('Lot ajouté avec succès')}catch(e:any){lotError.value=e?.data?.detail||t('inv_error_generic')}finally{lotSubmitting.value=false}}
function onCreateOrder(){editOrder.value=null;showOrderModal.value=true}
function onEditOrder(o:Order){editOrder.value=o;showOrderModal.value=true}
async function onDeleteOrder(o:Order){const ok=await confirmDialog({title:'Supprimer la commande',message:`Supprimer la commande "${o.product_name}" ?`,confirmLabel:'Supprimer',cancelLabel:'Annuler',variant:'danger'});if(!ok)return;try{await store.deleteOrder(o.id);toast.success('Commande supprimée')}catch(e:any){toast.error(e?.data?.detail||t('inv_error_generic'))}}
function onReceiveOrder(o:Order){selectedOrder.value=o;showReceiveModal.value=true}
function onImportDone(r:{imported:number;skipped:number;errors:string[]}){toast.success(`Import: ${r.imported} import\u00e9(s)${r.skipped>0?`, ${r.skipped} ignor\u00e9(s)`:''}`);loadData()}
function alertPriority(i:InventoryItem):{emoji:string;label:string}{if(i.quantity===0)return{emoji:'\ud83d\udce6',label:t('inv_alert_out_of_stock')};if(i.status==='Expir\u00e9')return{emoji:'\ud83d\udeab',label:t('inv_alert_expired')};if(i.status==='Proche p\u00e9remption')return{emoji:'\u23f0',label:t('inv_alert_soon_expiry')};return{emoji:'\u26a0\ufe0f',label:t('inv_alert_low')}}
onMounted(()=>loadData())
</script>
<template>
<div class="page">
<div class="page-header"><div><div class="page-title">{{ t('nav_inventory') }}</div><div class="page-subtitle">{{ t('inv_subtitle') }}</div></div><div class="header-actions"><button v-if="activeTab==='stock'" class="btn btn-blue" @click="onAddItem">+ {{ t('inv_add_item') }}</button><button v-if="activeTab==='stock'" class="btn btn-ghost" @click="showImportWizard=true">\ud83d\udce4 {{ t('inv_import') }}</button><button v-if="activeTab==='orders'" class="btn btn-blue" @click="onCreateOrder">+ {{ t('order_add') }}</button></div></div>
<div class="tab-bar"><button v-for="tab in [{key:'stock'as const,label:'\ud83d\udce6 Stock & Lots',count:store.total},{key:'orders'as const,label:'\ud83d\udccb Commandes',count:store.totalOrders},{key:'alerts'as const,label:'\ud83d\udd14 Alertes',count:store.alerts.length}]" :key="tab.key" :class="['tab-btn',{active:activeTab===tab.key}]" @click="activeTab=tab.key">{{ tab.label }}<span v-if="tab.count>0" class="tab-badge">{{ tab.count }}</span></button></div>
<div v-if="activeTab==='stock'" class="tab-content">
<div class="filters-row"><div class="search-box"><input v-model="store.invFilters.search" type="text" class="search-input" :placeholder="t('inv_search_placeholder')" /></div><select v-model="store.invFilters.category" class="filter-select"><option value="">{{ t('inv_all_categories') }}</option><option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option></select><select v-model="store.invFilters.status" class="filter-select"><option value="">{{ t('inv_all_statuses') }}</option><option value="Neuf">Neuf</option><option value="Ouvert">Ouvert</option><option value="Proche p\u00e9remption">Proche p\u00e9remption</option><option value="Expir\u00e9">Expir\u00e9</option></select><label class="checkbox-label"><input v-model="store.invFilters.showExhausted" type="checkbox" />{{ t('inv_show_exhausted') }}</label></div>
<div v-if="store.loading" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.items.length===0" icon="inventory" :message="t('inv_empty')" :description="t('inv_empty_add')" />
<div v-else class="table-card"><table class="table"><thead><tr><th>{{ t('inv_col_name') }}</th><th>{{ t('inv_col_cat') }}</th><th>{{ t('inv_col_supplier') }}</th><th>{{ t('inv_col_ref') }}</th><th>{{ t('inv_col_qty') }}</th><th>{{ t('inv_col_status') }}</th><th>{{ t('inv_col_expiry') }}</th><th>{{ t('inv_col_loc') }}</th><th></th></tr></thead><tbody><tr v-for="item in store.items" :key="item.id"><td><div class="cell-name">{{ item.name }}</div><div v-if="item.conditions" class="cell-sub">{{ item.conditions }}</div></td><td><AppBadge v-if="item.category" variant="purple">{{ item.category }}</AppBadge></td><td class="cell-muted">{{ item.supplier||'\u2014' }}</td><td><span>{{ item.reference||'\u2014' }}</span><span v-if="item.lot" class="lot-badge">{{ item.lot }}</span></td><td><span :class="['qty-badge',item.quantity<=0?'qty-zero':item.quantity<=item.threshold?'qty-low':'qty-ok']">{{ item.quantity }} {{ item.unit||'' }}</span></td><td><AppBadge :variant="statusVariant(item.status)">{{ item.status }}</AppBadge></td><td><span :class="['expiry-text',expiryColor(item.date_expiry)]">{{ formatDate(item.date_expiry) }}</span></td><td class="cell-muted">{{ item.location||'\u2014' }}</td><td><div class="cell-actions"><button class="action-btn" @click="onEditItem(item)">\u270f\ufe0f</button><button class="action-btn" @click="onAddLot(item)">\ud83d\udce6</button><button class="action-btn action-danger" @click="onDeleteItem(item)">\ud83d\uddd1</button></div></td></tr></tbody></table></div>
<div v-if="store.pages>1" class="pagination"><button class="page-btn" :disabled="store.page<=1" @click="store.fetchItems(store.page-1)">\u2190</button><span class="page-info">{{ store.page }}/{{ store.pages }}</span><button class="page-btn" :disabled="store.page>=store.pages" @click="store.fetchItems(store.page+1)">\u2192</button></div>
</div>
<div v-if="activeTab==='orders'" class="tab-content">
<div class="filters-row"><div class="search-box"><input v-model="store.orderFilters.search" type="text" class="search-input" :placeholder="t('inv_search_placeholder')" @input="store.fetchOrders(1)" /></div><select v-model="orderStatusFilter" class="filter-select" @change="store.orderFilters.status=orderStatusFilter;store.fetchOrders(1)"><option value="">{{ t('inv_all_statuses') }}</option><option value="a_commander">\u00c0 commander</option><option value="en_cours">En cours</option><option value="recu">Re\u00e7u</option><option value="retard">Retard\u00e9</option><option value="annule">Annul\u00e9</option></select></div>
<div v-if="store.loadingOrders" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.orders.length===0" icon="inventory" :message="t('order_empty')" :description="t('order_empty_add')" />
<div v-else class="table-card"><table class="table"><thead><tr><th>{{ t('order_product_name') }}</th><th>{{ t('order_supplier') }}</th><th>{{ t('inv_col_qty') }}</th><th>{{ t('order_responsible') }}</th><th>{{ t('order_date') }}</th><th>{{ t('order_delivery_date') }}</th><th>{{ t('inv_col_status') }}</th><th></th></tr></thead><tbody><tr v-for="order in store.orders" :key="order.id"><td><div class="cell-name">{{ order.product_name }}</div><div class="cell-sub">{{ order.reference||'' }}</div></td><td class="cell-muted">{{ order.supplier||'\u2014' }}</td><td>{{ order.quantity }} {{ order.unit||'' }}</td><td class="cell-muted">{{ order.responsible||'\u2014' }}</td><td>{{ formatDate(order.order_date) }}</td><td>{{ formatDate(order.delivery_date) }}</td><td><AppBadge :variant="orderStatusVariant(order.status)">{{ orderStatusLabel(order.status) }}</AppBadge></td><td><div class="cell-actions"><button class="action-btn" @click="onEditOrder(order)">\u270f\ufe0f</button><button v-if="order.status!=='recu'&&order.status!=='annule'" class="action-btn action-receive" @click="onReceiveOrder(order)">\u2705</button><button class="action-btn action-danger" @click="onDeleteOrder(order)">\ud83d\uddd1</button></div></td></tr></tbody></table></div>
<div v-if="store.orderPages>1" class="pagination"><button class="page-btn" :disabled="store.ordersPage<=1" @click="store.fetchOrders(store.ordersPage-1)">\u2190</button><span class="page-info">{{ store.ordersPage }}/{{ store.orderPages }}</span><button class="page-btn" :disabled="store.ordersPage>=store.orderPages" @click="store.fetchOrders(store.ordersPage+1)">\u2192</button></div>
</div>
<div v-if="activeTab==='alerts'" class="tab-content">
<div v-if="store.loadingAlerts" class="loading-state">{{ t('general_loading') }}</div>
<AppEmptyState v-else-if="store.alerts.length===0" icon="alerts" :message="t('inv_no_alerts')" :description="t('inv_no_alerts_desc')" />
<div v-else class="alerts-grid"><div v-for="item in store.alerts" :key="item.id" class="alert-card"><div class="alert-header"><span class="alert-emoji">{{ alertPriority(item).emoji }}</span><span class="alert-priority">{{ alertPriority(item).label }}</span><AppBadge variant="purple">{{ item.name }}</AppBadge></div><div class="alert-body"><div class="alert-meta"><span>Qte: <strong>{{ item.quantity }}</strong></span><span v-if="item.date_expiry">Exp: {{ formatDate(item.date_expiry) }}</span></div></div><div class="alert-footer"><AppBadge :variant="statusVariant(item.status)">{{ item.status }}</AppBadge><button class="btn btn-sm btn-blue" @click="activeTab='stock'">{{ t('inv_view_item') }}</button></div></div></div>
</div>
<InvModal :open="showInvModal" :edit-item="editItem" @close="showInvModal=false" @saved="loadData()" />
<InvImportWizard :open="showImportWizard" @close="showImportWizard=false" @imported="onImportDone" />
<OrderModal :open="showOrderModal" :edit-order="editOrder" :inv-items="invForSelect" @close="showOrderModal=false" @saved="loadOrders()" />
<OrderReceiveModal :open="showReceiveModal" :order="selectedOrder" @close="showReceiveModal=false" @received="loadOrders();loadData()" />
<AppModal :open="showAddLotModal" :title="'Ajouter un lot '+(lotTarget?' \u2014 '+lotTarget.name:'')" width="480px" @close="showAddLotModal=false">
<form @submit.prevent="onSubmitLot" class="lot-form"><div class="form-grid"><div class="form-group"><label>Qte a ajouter</label><input v-model.number="lotForm.quantity_to_add" type="number" min="0" class="input" /></div><div class="form-group"><label>Lot</label><input v-model="lotForm.lot" type="text" class="input" /></div><div class="form-group"><label>Batch</label><input v-model="lotForm.batch" type="text" class="input" /></div><div class="form-group"><label>Reception</label><input v-model="lotForm.date_reception" type="date" class="input" /></div><div class="form-group"><label>Ouverture</label><input v-model="lotForm.date_ouverture" type="date" class="input" /></div><div class="form-group"><label>Peremption</label><input v-model="lotForm.date_expiry" type="date" class="input" /></div></div><div v-if="lotError" class="form-error">{{ lotError }}</div></form>
<template #footer><button class="btn btn-ghost" @click="showAddLotModal=false">{{ t('general_cancel') }}</button><button class="btn btn-blue" :disabled="lotSubmitting" @click="onSubmitLot">{{ lotSubmitting?t('general_loading'):'Ajouter le lot' }}</button></template>
</AppModal>
</div>
</template>
<style scoped>
.tab-bar{display:flex;gap:4px;margin-bottom:20px;background:var(--surface);border-radius:8px;padding:4px}
.tab-btn{flex:1;background:transparent;border:none;color:var(--text2);padding:10px 16px;border-radius:6px;font-size:13px;font-weight:600;cursor:pointer;transition:.15s;display:flex;align-items:center;justify-content:center;gap:8px;font-family:inherit}
.tab-btn:hover{color:var(--text)}.tab-btn.active{background:var(--surface3);color:var(--cyan)}
.tab-badge{background:var(--cyan-dim);color:var(--cyan);padding:1px 7px;border-radius:10px;font-size:11px;font-weight:700}
.filters-row{display:flex;gap:10px;align-items:center;margin-bottom:16px;flex-wrap:wrap}
.search-box{display:flex;align-items:center;gap:8px;background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:8px 12px;color:var(--text2);flex:1;min-width:200px}
.search-input{background:none;border:none;color:var(--text);font-size:13px;flex:1;outline:none;font-family:inherit}
.filter-select{background:var(--surface);border:1px solid var(--border);border-radius:8px;color:var(--text);padding:8px 10px;font-size:13px;font-family:inherit;cursor:pointer}
.checkbox-label{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--text2);cursor:pointer;white-space:nowrap}
.header-actions{display:flex;gap:8px}
.btn-ghost{background:transparent;color:var(--text2);border:1px solid var(--border);padding:8px 16px;border-radius:8px;font-size:13px;font-weight:600;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-family:inherit;transition:.15s}
.btn-ghost:hover{border-color:var(--cyan);color:var(--cyan)}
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
</style>
