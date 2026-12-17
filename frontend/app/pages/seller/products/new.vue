<template>
  <!-- pb-32 leaves room for the fixed action bar on mobile -->
  <div class="p-4 sm:p-6 pb-32 lg:pb-10">
    <!-- Header -->
    <div class="mb-6 sm:mb-8">
      <nav class="flex items-center gap-1.5 text-[11px] font-black uppercase tracking-wider text-gray-400 mb-3 sm:mb-4 flex-wrap">
        <NuxtLink :to="localePath('/seller/products')" class="hover:text-[#10b481] transition-colors">{{ t('seller.myProducts') }}</NuxtLink>
        <i class="bx bx-chevron-right text-base"></i>
        <span class="text-[#10b481]">{{ t('seller.newProduct') }}</span>
      </nav>
      <h2 class="text-2xl sm:text-3xl font-black text-[#112830] tracking-tight">{{ t('seller.newProductTitle') }}</h2>
      <p class="text-gray-500 font-medium text-sm mt-1">{{ t('seller.productsDesc') }}</p>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-10">
      <!-- Form Section -->
      <div class="lg:col-span-2 space-y-6">
        <div class="bg-white rounded-3xl sm:rounded-[2.5rem] border border-gray-50 p-5 sm:p-8 lg:p-10 shadow-sm space-y-6 sm:space-y-8">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-5 sm:gap-8">
            <div class="space-y-2">
              <label :class="labelClass">{{ t('seller.productNameLabel') }}</label>
              <input v-model="form.name" type="text" autocomplete="off"
                :placeholder="t('sellerProductsNew.eGBagOfOrganicFertiliser')" :class="inputClass">
            </div>
            <div class="space-y-2">
              <label :class="labelClass">{{ t('seller.productCategoryLabel') }}</label>
              <select v-model="form.category" :class="inputClass">
                <option :value="null">{{ t('seller.productCategoryLabel') }}</option>
                <option v-for="cat in categories" :key="cat.id" :value="cat.id">{{ cat.name }}</option>
              </select>
            </div>
          </div>

          <!-- Price + stock side by side on phones, unit full width below -->
          <div class="grid grid-cols-2 md:grid-cols-3 gap-4 sm:gap-8">
            <div class="space-y-2">
              <label :class="labelClass">{{ t('seller.productPriceLabel') }}</label>
              <input v-model="form.price" type="number" inputmode="decimal" min="0" step="any" :class="inputClass">
            </div>
            <div class="space-y-2">
              <label :class="labelClass">{{ t('seller.productStockLabel') }}</label>
              <input v-model="form.stock" type="number" inputmode="numeric" min="0" step="1" :class="inputClass">
            </div>
            <div class="space-y-2 col-span-2 md:col-span-1">
              <label :class="labelClass">{{ t('seller.productUnitLabel') }}</label>
              <input v-model="form.unit" type="text" autocomplete="off"
                :placeholder="t('sellerProductsNew.pcsBagsLitres')" :class="inputClass">
            </div>
          </div>

          <div class="space-y-2">
            <label :class="labelClass">{{ t('seller.productDescLabel') }}</label>
            <textarea v-model="form.description" rows="5"
              :class="[inputClass, 'resize-none']"
              :placeholder="t('sellerProductsNew.giveMoreDetailsAboutYourProductToAttract')"></textarea>
          </div>
        </div>
      </div>

      <!-- Media + actions -->
      <div class="space-y-6">
        <div class="bg-white rounded-3xl sm:rounded-[2.5rem] border border-gray-50 p-5 sm:p-8 shadow-sm">
          <label :class="[labelClass, 'block mb-4']">{{ t('seller.productImageLabel') }}</label>

          <div @click="openFilePicker"
            class="group cursor-pointer border-2 border-dashed border-gray-200 rounded-2xl sm:rounded-3xl p-6 sm:p-8 text-center hover:border-[#10b481] hover:bg-[#10b481]/5 active:bg-[#10b481]/5 transition-all">
            <input type="file" ref="fileInput" multiple accept="image/png,image/jpeg" class="hidden" @change="handleFiles" />
            <div class="w-14 h-14 sm:w-16 sm:h-16 bg-gray-50 rounded-2xl flex items-center justify-center mx-auto mb-3 sm:mb-4 sm:group-hover:scale-110 transition-transform">
              <i class="bx bx-cloud-upload text-3xl text-gray-300 group-hover:text-[#10b481]"></i>
            </div>
            <p class="text-sm font-black text-[#112830]">{{ t('seller.addProduct') }}</p>
            <p class="text-[11px] text-gray-400 font-bold mt-1 uppercase tracking-wider">{{ t('sellerProductsNew.pngOrJpgUpTo5Mb') }}</p>
          </div>

          <div v-if="previews.length" class="grid grid-cols-3 sm:grid-cols-4 lg:grid-cols-3 gap-2 mt-5 sm:mt-6">
            <div v-for="(img, i) in previews" :key="img.slice(-40) + i"
              class="relative group aspect-square rounded-xl overflow-hidden border border-gray-100 shadow-sm">
              <img :src="img" class="w-full h-full object-cover" alt="" />
              <!-- Always visible on touch screens, hover-only on devices with a mouse -->
              <button type="button" @click="removeImage(i)" :aria-label="t('dashboard.delete')"
                class="absolute top-1 right-1 w-8 h-8 rounded-full bg-rose-500 text-white flex items-center justify-center shadow
                       [@media(hover:hover)]:opacity-0 [@media(hover:hover)]:group-hover:opacity-100 transition-opacity">
                <i class="bx bx-trash text-base"></i>
              </button>
            </div>
          </div>
        </div>

        <!-- Fixed bottom bar on mobile, normal block on desktop -->
        <div class="fixed bottom-0 inset-x-0 z-40 bg-white/95 backdrop-blur border-t border-gray-100 px-4 pt-3
                    pb-[max(0.75rem,env(safe-area-inset-bottom))] flex gap-3
                    lg:static lg:bg-transparent lg:backdrop-blur-none lg:border-0 lg:p-2 lg:flex-col lg:gap-4">
          <button @click="navigateTo(localePath('/seller/products'))" :disabled="submitting"
            class="flex-1 lg:flex-none lg:w-full order-1 lg:order-2 min-h-[48px] py-3.5 lg:py-5 bg-white text-[#112830] border border-gray-200 rounded-2xl font-black text-xs uppercase tracking-widest hover:bg-gray-50 transition-all disabled:opacity-50">
            {{ t('dashboard.cancel') }}
          </button>
          <button @click="handleSubmit" :disabled="submitting"
            class="flex-[2] lg:flex-none lg:w-full order-2 lg:order-1 min-h-[48px] py-3.5 lg:py-5 bg-[#10b481] text-white rounded-2xl font-black text-xs uppercase tracking-widest shadow-lg lg:shadow-xl shadow-[#10b481]/20 lg:hover:-translate-y-1 active:scale-95 transition-all flex items-center justify-center gap-3 disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100">
            <i v-if="submitting" class="bx bx-loader-alt animate-spin text-xl"></i>
            {{ t('sellerProductsNew.publishMyProduct') }}
          </button>
        </div>
      </div>
    </div>

    <transition name="slide-up">
      <div v-if="toast.visible"
        class="fixed bottom-24 lg:bottom-6 left-1/2 -translate-x-1/2 z-[100] w-[calc(100%-2rem)] max-w-md px-5 py-3 rounded-2xl shadow-xl flex items-center gap-3 text-sm font-bold"
        :class="toast.type === 'success' ? 'bg-[#112830] text-white' : 'bg-rose-500 text-white'">
        <i :class="toast.type === 'success' ? 'bx bx-check-circle' : 'bx bx-error-circle'" class="text-lg flex-shrink-0"></i>
        <span class="min-w-0 break-words">{{ toast.message }}</span>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount } from 'vue';
import { useKycGuard } from '~/composables/useKycGuard';

definePageMeta({ layout: 'dashboard' });

const localePath = useLocalePath();
const { t } = useI18n();
const { requireKyc } = useKycGuard();
const { apiFetch } = useApi();

// Shared classes. text-base on mobile avoids iOS Safari zooming into inputs (needs >= 16px).
const labelClass = 'text-[11px] font-black text-gray-400 uppercase tracking-wider ml-1';
const inputClass =
  'w-full px-4 sm:px-6 py-3.5 sm:py-4 bg-gray-50 border-none rounded-2xl text-base sm:text-sm font-bold text-[#112830] ' +
  'focus:ring-4 focus:ring-[#10b481]/10 transition-all outline-none min-h-[48px]';

// ---------- Toast ----------
const submitting = ref(false);
const toast = ref({ visible: false, message: '', type: 'success' as 'success' | 'error' });
let toastTimer: ReturnType<typeof setTimeout> | null = null;

function showToast(message: string, type: 'success' | 'error' = 'success') {
  if (toastTimer) clearTimeout(toastTimer);
  toast.value = { visible: true, message, type };
  toastTimer = setTimeout(() => (toast.value.visible = false), 3500);
}

onBeforeUnmount(() => {
  if (toastTimer) clearTimeout(toastTimer);
});

// ---------- State ----------
const categories = ref<any[]>([]);
const previews = ref<string[]>([]);
const files = ref<File[]>([]);
const fileInput = ref<HTMLInputElement | null>(null);

const form = ref({
  name: '',
  price: '' as string | number,
  stock: '' as string | number,
  unit: '',
  category: null as number | null,
  description: '',
  source_type: 'RESALE',
});

onMounted(async () => {
  try {
    const res = await apiFetch('/api/catalogue/categories/');
    categories.value = res.results || res;
  } catch (err) {
    console.error('Failed to load categories', err);
  }
});

// ---------- Images ----------
const MAX_SIZE = 5 * 1024 * 1024; // 5 MB
const ALLOWED_TYPES = ['image/png', 'image/jpeg'];

function openFilePicker() {
  fileInput.value?.click();
}

const handleFiles = (event: Event) => {
  const input = event.target as HTMLInputElement;
  const selected = Array.from(input.files || []);

  selected.forEach((file) => {
    if (!ALLOWED_TYPES.includes(file.type)) {
      showToast(t('seller.imageTypeError', { name: file.name }), 'error');
      return;
    }
    if (file.size > MAX_SIZE) {
      showToast(t('seller.imageSizeError', { name: file.name }), 'error');
      return;
    }
    files.value.push(file);
    const reader = new FileReader();
    reader.onload = (e) => previews.value.push(e.target?.result as string);
    reader.readAsDataURL(file);
  });

  input.value = '';
};

const removeImage = (index: number) => {
  files.value.splice(index, 1);
  previews.value.splice(index, 1);
};

// ---------- Submit ----------
const handleSubmit = async () => {
  if (submitting.value) return;
  if (!requireKyc()) return;

  if (!form.value.name.trim() || form.value.price === '') {
    showToast(t('seller.fillRequired'), 'error');
    return;
  }
  if (Number(form.value.price) <= 0) {
    showToast(t('seller.priceInvalid'), 'error');
    return;
  }
  if (form.value.stock !== '' && Number(form.value.stock) < 0) {
    showToast(t('seller.stockInvalid'), 'error');
    return;
  }

  submitting.value = true;
  try {
    const formData = new FormData();
    Object.entries(form.value).forEach(([key, value]) => {
      if (value !== null && value !== '') formData.append(key, String(value));
    });

    files.value.forEach((file) => {
      formData.append('uploaded_images', file);
    });

    await apiFetch('/api/catalogue/products/', {
      method: 'POST',
      body: formData,
    });

    navigateTo(localePath('/seller/products'));
  } catch (err: any) {
    console.error('Failed to create product', err);
    const data = err?.data;
    const detail =
      data && typeof data === 'object'
        ? Object.entries(data)
            .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
            .join(' | ')
        : null;
    showToast(detail || t('seller.publishError'), 'error');
  } finally {
    submitting.value = false;
  }
};
</script>

<style scoped>
.slide-up-enter-active,
.slide-up-leave-active {
  transition: all 0.3s ease;
}
.slide-up-enter-from,
.slide-up-leave-to {
  opacity: 0;
  transform: translate(-50%, 20px);
}
</style>