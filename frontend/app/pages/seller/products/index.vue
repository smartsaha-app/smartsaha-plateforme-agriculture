<template>
  <div class="min-h-screen bg-[#f8fafc] p-4 sm:p-6 md:p-8 space-y-4 sm:space-y-6">

    <!-- ===== HEADER ===== -->
    <PageHeader :title="t('seller.productsTitle')">
      <template #subtitle>
        <i class="bx bx-store"></i>
        {{ t('seller.productsDesc') }}
      </template>
      <template #breadcrumb>
        <NuxtLink :to="localePath('/seller/dashboard')" class="flex items-center gap-1 hover:text-[#10b481] transition-colors">
          <i class="bx bx-home text-sm"></i>
          <span>{{ t('dashboard.home') }}</span>
        </NuxtLink>
        <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
        <span class="text-[#10b481]">{{ t('dashboard.myProducts') }}</span>
      </template>
    </PageHeader>

    <div class="flex sm:justify-end sm:-mt-2">
      <button @click="handleAddProduct"
        class="w-full sm:w-auto min-h-[44px] flex items-center justify-center gap-2 px-4 py-2.5 bg-[#112830] text-white rounded-xl text-sm font-bold hover:bg-[#10b481] active:scale-[0.98] transition-all shadow-sm">
        <i class="bx bx-plus text-base"></i>
        {{ t('seller.addProduct') }}
      </button>
    </div>

    <!-- ===== FILTERS ===== -->
    <!-- Mobile: search on its own row, then selects in a 2-column grid. Desktop: single row. -->
    <div class="bg-white rounded-2xl border border-gray-100 shadow-sm p-3 grid grid-cols-2 gap-2 md:flex md:items-center">
      <!-- Recherche -->
      <div class="col-span-2 md:flex-1 md:min-w-[160px] relative">
        <i class="bx bx-search absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-base pointer-events-none"></i>
        <input v-model="search" type="search" :placeholder="t('seller.searchProduct')"
          class="w-full min-h-[44px] pl-9 pr-9 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-base md:text-sm outline-none focus:ring-2 focus:ring-[#10b481]/20 focus:border-[#10b481]/30 transition-all font-medium text-[#112830]" />
        <button v-if="search" @click="search = ''" aria-label="Clear"
          class="absolute right-1 top-1/2 -translate-y-1/2 w-9 h-9 flex items-center justify-center text-gray-300 hover:text-gray-500">
          <i class="bx bx-x text-lg"></i>
        </button>
      </div>

      <div class="hidden md:block w-px h-7 bg-gray-100 flex-shrink-0"></div>

      <!-- Catégorie -->
      <div class="relative md:flex-shrink-0">
        <i class="bx bx-category absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm pointer-events-none"></i>
        <select v-model="filterCategory"
          class="w-full md:w-auto min-h-[44px] pl-8 pr-7 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm md:text-xs font-bold text-[#112830] outline-none focus:ring-2 focus:ring-[#10b481]/20 appearance-none cursor-pointer transition-all"
          :class="filterCategory ? 'border-[#10b481]/40 bg-emerald-50 text-[#10b481]' : ''">
          <option value="">{{ t('seller.category') }}</option>
          <option v-for="cat in dynamicCategories" :key="cat" :value="cat">{{ cat }}</option>
        </select>
        <i class="bx bx-chevron-down absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none text-xs"></i>
      </div>

      <!-- Statut -->
      <div class="relative md:flex-shrink-0">
        <i class="bx bx-toggle-right absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm pointer-events-none"></i>
        <select v-model="filterStatus"
          class="w-full md:w-auto min-h-[44px] pl-8 pr-7 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm md:text-xs font-bold text-[#112830] outline-none focus:ring-2 focus:ring-[#10b481]/20 appearance-none cursor-pointer transition-all"
          :class="filterStatus ? 'border-[#10b481]/40 bg-emerald-50 text-[#10b481]' : ''">
          <option value="">{{ t('dashboard.status') }}</option>
          <option value="active">{{ t('seller.filterActive') }}</option>
          <option value="inactive">{{ t('seller.filterInactive') }}</option>
        </select>
        <i class="bx bx-chevron-down absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none text-xs"></i>
      </div>

      <!-- Tri -->
      <div class="relative md:flex-shrink-0" :class="hasFilters ? '' : 'col-span-2 md:col-span-1'">
        <i class="bx bx-sort absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm pointer-events-none"></i>
        <select v-model="sortBy"
          class="w-full md:w-auto min-h-[44px] pl-8 pr-7 py-2.5 bg-gray-50 border border-gray-100 rounded-xl text-sm md:text-xs font-bold text-[#112830] outline-none focus:ring-2 focus:ring-[#10b481]/20 appearance-none cursor-pointer transition-all"
          :class="sortBy ? 'border-[#10b481]/40 bg-emerald-50 text-[#10b481]' : ''">
          <option value="">{{ t('seller.sortLabel') }}</option>
          <option value="name_asc">{{ t('seller.sortName_asc') }}</option>
          <option value="name_desc">{{ t('seller.sortName_desc') }}</option>
          <option value="price_asc">{{ t('seller.sortPrice_asc') }}</option>
          <option value="price_desc">{{ t('seller.sortPrice_desc') }}</option>
          <option value="stock_desc">{{ t('seller.sortStock_desc') }}</option>
        </select>
        <i class="bx bx-chevron-down absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none text-xs"></i>
      </div>

      <!-- Reset -->
      <button v-if="hasFilters" @click="resetFilters"
        class="min-h-[44px] flex items-center justify-center gap-1 px-3 py-2.5 rounded-xl bg-rose-50 border border-rose-100 text-rose-500 text-xs font-bold hover:bg-rose-100 transition-colors md:flex-shrink-0">
        <i class="bx bx-x-circle text-sm"></i>
        {{ t('seller.reset') }}
      </button>

      <span class="col-span-2 text-center md:text-right md:col-span-1 md:ml-auto text-xs font-bold text-gray-400 whitespace-nowrap md:flex-shrink-0">
        {{ $t('common.products', filteredProducts.length) }}
      </span>
    </div>

    <!-- ===== LOADING ===== -->
    <div v-if="loading" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
      <div v-for="i in 6" :key="i" class="h-72 bg-white rounded-2xl border border-gray-100 animate-pulse"></div>
    </div>

    <!-- ===== EMPTY ===== -->
    <div v-else-if="filteredProducts.length === 0" class="bg-white py-16 sm:py-24 px-4 rounded-2xl border border-gray-100 text-center space-y-5 shadow-sm">
      <div class="w-16 h-16 sm:w-20 sm:h-20 bg-gray-50 rounded-2xl flex items-center justify-center mx-auto">
        <i class="bx bx-store text-4xl text-gray-200"></i>
      </div>
      <div>
        <h3 class="text-base font-black text-[#112830]">
          {{ hasFilters ? t('seller.noResults') : t('seller.noProducts') }}
        </h3>
        <p class="text-sm text-gray-400 mt-1 max-w-xs mx-auto">
          {{ hasFilters ? t('seller.noResultsDesc') : t('seller.noProductsDesc') }}
        </p>
      </div>
      <button v-if="!hasFilters" @click="handleAddProduct"
        class="inline-flex items-center justify-center gap-2 min-h-[44px] px-5 py-2.5 bg-[#112830] text-white rounded-xl font-bold text-sm hover:bg-[#10b481] transition-all shadow-sm">
        <i class="bx bx-plus"></i>
        {{ t('seller.createProduct') }}
      </button>
    </div>

    <!-- ===== GRID ===== -->
    <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
      <div v-for="product in filteredProducts" :key="product.id"
        class="group bg-white rounded-2xl border border-gray-100 shadow-sm md:hover:shadow-md transition-all duration-300 overflow-hidden flex flex-col">

        <!-- Image -->
        <div class="relative h-44 sm:h-48 bg-gray-50 overflow-hidden">
          <ProductImage :src="product.image_url" :alt="product.name" :label="product.category_name" />
          <div class="absolute top-3 left-3">
            <span :class="product.is_active ? 'bg-[#10b481] text-white' : 'bg-rose-500 text-white'"
              class="px-2.5 py-1 rounded-full text-[10px] font-black uppercase tracking-wider">
              {{ product.is_active ? t('seller.statusActive') : t('seller.statusHidden') }}
            </span>
          </div>
          <div class="absolute top-3 right-3 flex gap-2">
            <NuxtLink :to="localePath(`/seller/products/edit/${product.id}`)" :aria-label="t('seller.editProduct')"
              class="w-10 h-10 sm:w-8 sm:h-8 bg-white/90 backdrop-blur-sm rounded-lg flex items-center justify-center text-[#112830] hover:bg-[#112830] hover:text-white transition-all shadow-sm">
              <i class="bx bx-edit-alt text-base sm:text-sm"></i>
            </NuxtLink>
            <button @click.stop="openDeleteModal(product)" :aria-label="t('dashboard.delete')"
              class="w-10 h-10 sm:w-8 sm:h-8 bg-white/90 backdrop-blur-sm rounded-lg flex items-center justify-center text-rose-400 hover:bg-rose-500 hover:text-white transition-all shadow-sm">
              <i class="bx bx-trash text-base sm:text-sm"></i>
            </button>
          </div>
        </div>

        <!-- Infos -->
        <div class="p-4 sm:p-5 flex-1 flex flex-col gap-3">
          <div class="flex justify-between items-start gap-2">
            <div class="min-w-0">
              <h4 class="text-sm font-black text-[#112830] md:group-hover:text-[#10b481] transition-colors truncate">{{ product.name }}</h4>
              <p class="text-[10px] font-black text-gray-400 uppercase tracking-wider truncate">{{ product.category_name || t('seller.generalCategory') }}</p>
            </div>
            <p class="text-base font-black text-[#112830] flex-shrink-0 whitespace-nowrap">{{ product.price }} <span class="text-[10px] text-gray-400">Ar</span></p>
          </div>

          <div class="grid grid-cols-2 gap-2">
            <div class="p-2.5 bg-gray-50 rounded-xl flex items-center gap-2 min-w-0">
              <i class="bx bx-package text-[#10b481] text-lg flex-shrink-0"></i>
              <div class="min-w-0">
                <p class="text-[10px] font-black text-gray-400 uppercase tracking-wider leading-none mb-0.5">{{ t('seller.stock') }}</p>
                <p class="text-xs font-black text-[#112830] truncate">{{ product.stock }} {{ product.unit }}</p>
              </div>
            </div>
            <div class="p-2.5 bg-gray-50 rounded-xl flex items-center gap-2 min-w-0">
              <i class="bx bx-cart text-blue-500 text-lg flex-shrink-0"></i>
              <div class="min-w-0">
                <p class="text-[10px] font-black text-gray-400 uppercase tracking-wider leading-none mb-0.5">{{ t('seller.sales') }}</p>
                <p class="text-xs font-black text-[#112830]">{{ product.sales_count || 0 }}</p>
              </div>
            </div>
          </div>

          <div class="mt-auto flex gap-2">
            <button @click="toggleStatus(product)"
              class="flex-1 min-h-[44px] py-2.5 bg-gray-50 border border-gray-100 text-gray-500 hover:text-[#112830] rounded-xl font-black text-[11px] uppercase tracking-wider transition-all hover:bg-gray-100 active:bg-gray-100">
              {{ product.is_active ? t('seller.deactivate') : t('seller.activate') }}
            </button>
            <NuxtLink :to="localePath(`/seller/products/edit/${product.id}`)"
              class="flex-1 min-h-[44px] flex items-center justify-center py-2.5 bg-[#112830] text-white rounded-xl font-black text-[11px] uppercase tracking-wider hover:bg-[#10b481] transition-all text-center">
              {{ t('seller.editProduct') }}
            </NuxtLink>
          </div>
        </div>
      </div>
    </div>

    <!-- ===== DELETE MODAL ===== -->
    <div v-if="productToDelete" class="fixed inset-0 z-[100] flex items-end sm:items-center justify-center p-4 sm:p-6 backdrop-blur-sm bg-black/30"
      @click.self="productToDelete = null">
      <div class="bg-white w-full max-w-sm rounded-2xl p-6 sm:p-8 shadow-2xl space-y-5 border border-gray-100 pb-[max(1.5rem,env(safe-area-inset-bottom))]">
        <div class="text-center space-y-3">
          <div class="w-14 h-14 bg-rose-50 rounded-2xl flex items-center justify-center mx-auto">
            <i class="bx bx-trash text-2xl text-rose-500"></i>
          </div>
          <div>
            <h2 class="text-base font-black text-[#112830]">{{ t('seller.deleteProduct') }}</h2>
            <p class="text-sm text-gray-400 mt-1 break-words">
              "<span class="font-bold text-[#112830]">{{ productToDelete.name }}</span>" {{ t('seller.deleteProductPermanent') }}
            </p>
          </div>
        </div>
        <div class="flex gap-3">
          <button @click="productToDelete = null"
            class="flex-1 min-h-[48px] py-3 rounded-xl border border-gray-200 text-gray-500 font-bold text-sm hover:bg-gray-50 transition-colors">
            {{ t('dashboard.cancel') }}
          </button>
          <button @click="confirmDelete" :disabled="isDeleting"
            class="flex-1 min-h-[48px] py-3 rounded-xl bg-rose-500 text-white font-bold text-sm hover:bg-rose-600 transition-colors disabled:opacity-50 flex items-center justify-center gap-2">
            <div v-if="isDeleting" class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            <i v-else class="bx bx-trash"></i>
            {{ t('dashboard.delete') }}
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useKycGuard } from '~/composables/useKycGuard';

definePageMeta({ layout: 'dashboard' });

const localePath = useLocalePath();
const { t } = useI18n();
const router = useRouter();
const { requireKyc } = useKycGuard();
const { apiFetch } = useApi();

function handleAddProduct() {
  if (!requireKyc()) return;
  router.push(localePath('/seller/products/new'));
}

const products        = ref<any[]>([]);
const loading         = ref(true);
const search          = ref('');
const filterCategory  = ref('');
const filterStatus    = ref('');
const sortBy          = ref('');
const productToDelete = ref<any>(null);
const isDeleting      = ref(false);

const hasFilters = computed(() => !!(search.value || filterCategory.value || filterStatus.value || sortBy.value));

onMounted(async () => {
  try {
    const data = await apiFetch('/api/catalogue/products/?seller=me');
    products.value = data.results || data;
  } catch (err) {
    console.error('Erreur chargement produits', err);
  } finally {
    loading.value = false;
  }
});

const dynamicCategories = computed(() => {
  const cats = new Set<string>();
  products.value.forEach(p => { if (p.category_name) cats.add(p.category_name); });
  return [...cats].sort();
});

const filteredProducts = computed(() => {
  let list = products.value.filter(p => {
    const q = search.value.toLowerCase();
    const matchSearch   = !q || p.name?.toLowerCase().includes(q) || p.category_name?.toLowerCase().includes(q);
    const matchCategory = !filterCategory.value || p.category_name === filterCategory.value;
    const matchStatus   = !filterStatus.value
      || (filterStatus.value === 'active'   &&  p.is_active)
      || (filterStatus.value === 'inactive' && !p.is_active);
    return matchSearch && matchCategory && matchStatus;
  });
  if (sortBy.value === 'name_asc')   list = [...list].sort((a, b) => a.name.localeCompare(b.name));
  if (sortBy.value === 'name_desc')  list = [...list].sort((a, b) => b.name.localeCompare(a.name));
  if (sortBy.value === 'price_asc')  list = [...list].sort((a, b) => Number(a.price) - Number(b.price));
  if (sortBy.value === 'price_desc') list = [...list].sort((a, b) => Number(b.price) - Number(a.price));
  if (sortBy.value === 'stock_desc') list = [...list].sort((a, b) => Number(b.stock) - Number(a.stock));
  return list;
});

function resetFilters() {
  search.value = ''; filterCategory.value = ''; filterStatus.value = ''; sortBy.value = '';
}

function openDeleteModal(product: any) { productToDelete.value = product; }

async function confirmDelete() {
  if (!productToDelete.value) return;
  isDeleting.value = true;
  try {
    await apiFetch(`/api/catalogue/products/${productToDelete.value.id}/`, { method: 'DELETE' });
    products.value = products.value.filter(p => p.id !== productToDelete.value.id);
    productToDelete.value = null;
  } catch (err) { console.error('Erreur suppression', err); }
  finally { isDeleting.value = false; }
}

const toggleStatus = async (product: any) => {
  try {
    await apiFetch(`/api/catalogue/products/${product.id}/`, {
      method: 'PATCH', body: { is_active: !product.is_active },
    });
    product.is_active = !product.is_active;
  } catch (err) { console.error('Erreur toggle statut', err); }
};
</script>