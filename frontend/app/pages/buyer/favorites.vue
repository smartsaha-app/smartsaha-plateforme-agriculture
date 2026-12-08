<template>
    <div class="min-h-screen bg-[#f8fafc] p-6 md:p-8 space-y-6">
  
      <!-- ===== HEADER ===== -->
      <PageHeader :title="$t('buyer.favoritesTitle')">
        <template #subtitle>
          <i class="bx bx-heart"></i>
          {{ $t('buyer.favoritesDesc') }}
        </template>
        <template #breadcrumb>
          <NuxtLink :to="localePath('/buyer/dashboard')" class="flex items-center gap-1 hover:text-[#10b481] transition-colors">
            <i class="bx bx-home text-sm"></i>
            <span>{{ $t('dashboard.home') }}</span>
          </NuxtLink>
          <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
          <span class="text-[#10b481]">{{ $t('buyer.favorites') }}</span>
        </template>
      </PageHeader>
  
      <!-- Loading -->
      <div v-if="loading" class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-6 animate-pulse">
        <div v-for="i in 6" :key="i" class="h-72 bg-white rounded-2xl border border-gray-100"></div>
      </div>
  
      <!-- Empty -->
      <div v-else-if="favorites.length === 0" class="bg-white py-20 rounded-2xl border border-gray-100 text-center space-y-5 shadow-sm">
        <div class="w-20 h-20 bg-gray-50 rounded-2xl flex items-center justify-center mx-auto">
          <i class="bx bx-heart text-4xl text-gray-200"></i>
        </div>
        <div>
          <h3 class="text-base font-black text-[#112830]">{{ $t('buyer.noFavorites') }}</h3>
          <p class="text-sm text-gray-400 mt-1">{{ $t('buyer.noFavoritesDesc') }}</p>
        </div>
        <NuxtLink :to="localePath('/buyer/products')"
          class="inline-flex items-center gap-2 px-6 py-3 bg-[#10b481] text-white rounded-xl font-bold text-sm shadow-sm hover:bg-emerald-400 transition-all">
          <i class="bx bx-store"></i>
          {{ $t('buyer.discoverProducts') }}
        </NuxtLink>
      </div>
  
      <!-- Favorites grid -->
      <div v-else>
        <p class="text-xs font-bold text-gray-400 mb-4">
          {{ favorites.length }} {{ $t('buyer.favoritesCount') }}
        </p>
  
        <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-6">
          <div v-for="fav in favorites" :key="fav.id"
            class="bg-white rounded-2xl border border-gray-100 shadow-sm hover:shadow-md transition-all overflow-hidden group relative">
  
            <!-- Remove (heart) -->
            <button @click="handleRemove(fav.id)" :disabled="removingId === fav.id"
              class="absolute top-3 right-3 z-10 w-9 h-9 rounded-xl bg-white/90 backdrop-blur text-rose-500 flex items-center justify-center shadow-sm hover:bg-rose-500 hover:text-white transition-all disabled:opacity-50">
              <i class="bx bxs-heart text-lg"></i>
            </button>
  
            <!-- Image -->
            <NuxtLink :to="localePath(`/buyer/products/${fav.product_detail?.id}`)"
              class="block h-48 bg-gray-50 overflow-hidden border-b border-gray-100">
              <img v-if="fav.product_detail?.image" :src="fav.product_detail.image"
                class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
              <div v-else class="w-full h-full flex items-center justify-center text-gray-300">
                <i class="bx bx-image text-5xl"></i>
              </div>
            </NuxtLink>
  
            <!-- Info -->
            <div class="p-5 space-y-4">
              <div class="min-w-0">
                <h4 class="text-sm font-black text-[#112830] truncate">{{ fav.product_detail?.name }}</h4>
                <p class="text-base font-black text-[#10b481] mt-1">{{ fav.product_detail?.price }} Ar</p>
              </div>
  
              <button @click="handleAddToCart(fav)" :disabled="addingId === fav.id"
                class="w-full py-3 bg-[#112830] hover:bg-[#10b481] text-white rounded-xl font-bold text-sm transition-all flex items-center justify-center gap-2 disabled:opacity-50">
                <i class="bx bx-cart-add text-lg"></i>
                {{ $t('buyer.addToCart') }}
              </button>
            </div>
          </div>
        </div>
      </div>
  
      <!-- Toast -->
      <transition name="slide-up">
        <div v-if="toast.visible"
          class="fixed bottom-6 left-1/2 -translate-x-1/2 z-[100] px-5 py-3 rounded-2xl shadow-xl flex items-center gap-3 text-sm font-bold"
          :class="toast.type === 'error' ? 'bg-rose-500 text-white' : 'bg-[#112830] text-white'">
          <i :class="toast.type === 'error' ? 'bx bx-error-circle' : 'bx bx-check-circle text-[#10b481]'" class="text-lg"></i>
          {{ toast.message }}
        </div>
      </transition>
  
    </div>
  </template>
  
  <script setup lang="ts">
  import { ref, onMounted } from 'vue'
  import { useFavorites } from '~/composables/useFavorites'
  import { useMarketplace } from '~/composables/useMarketplace'
  
  const { t: tr } = useI18n()
  const localePath = useLocalePath()
  
  definePageMeta({ layout: 'dashboard' })
  
  const { favorites, loading, fetchFavorites, removeFavorite } = useFavorites()
  const { addToCart } = useMarketplace()
  
  const removingId = ref<number | string | null>(null)
  const addingId = ref<number | string | null>(null)
  const toast = ref({ visible: false, message: '', type: 'success' as 'success' | 'error' })
  
  function showToast(message: string, type: 'success' | 'error' = 'success') {
    toast.value = { visible: true, message, type }
    setTimeout(() => (toast.value.visible = false), 3000)
  }
  
  onMounted(() => fetchFavorites())
  
  async function handleRemove(favId: number | string) {
    removingId.value = favId
    try {
      await removeFavorite(favId)
      showToast(tr('buyer.removedFromFavorites'))
    } catch {
      showToast(tr('buyer.unableToRemoveFavorite'), 'error')
    } finally {
      removingId.value = null
    }
  }
  
  async function handleAddToCart(fav: any) {
    addingId.value = fav.id
    try {
      await addToCart(fav.product, 1)
      showToast(tr('buyer.addedToCart'))
    } catch (err: any) {
      showToast(err.data?.error || tr('buyer.errorAddingToCart'), 'error')
    } finally {
      addingId.value = null
    }
  }
  </script>
  
  <style scoped>
  .slide-up-enter-active, .slide-up-leave-active { transition: all 0.3s ease; }
  .slide-up-enter-from, .slide-up-leave-to { opacity: 0; transform: translate(-50%, 1rem); }
  </style>