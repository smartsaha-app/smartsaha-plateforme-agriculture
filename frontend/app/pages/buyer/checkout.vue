<template>
  <!-- ===== HEADER ===== -->
  <PageHeader :title="$t('buyer.deliveryInfoTitle')">
    <template #subtitle>
      {{ $t('buyer.deliveryDesc') }}
    </template>
    <template #breadcrumb>
      <NuxtLink :to="localePath('/buyer/dashboard')" class="flex items-center gap-1 hover:text-[#10b481] transition-colors">
        <i class="bx bx-home text-sm"></i>
        <span>{{ $t('dashboard.home') }}</span>
      </NuxtLink>
      <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
      <span class="text-[#10b481]">{{ $t('common.cart') }}</span>
      <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
      <span class="text-[#10b481]">{{ $t('buyer.checkoutTitle') }}</span>
    </template>
  </PageHeader>

  <div class="min-h-screen bg-gray-50/50 pt-4 pb-20 px-4">
    <div class="max-w-[1200px] mx-auto">
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-12">
        <!-- Delivery Form -->
        <div class="lg:col-span-2 space-y-8">
          <div class="bg-white rounded-[3rem] p-10 border border-gray-100 shadow-sm">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div class="space-y-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ t('buyer.fullNameLabel') }}</label>
                <input v-model="form.delivery_name" type="text" :placeholder="$t('common.eGJohnSmith')" class="w-full px-6 py-4 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830]" />
              </div>
              <div class="space-y-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ t('buyer.contactPhoneLabel') }}</label>
                <input v-model="form.delivery_phone" type="text" :placeholder="$t('common.eG261340000000')" class="w-full px-6 py-4 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830]" />
              </div>
              <div class="space-y-2 md:col-span-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ t('buyer.checkoutDesc') }}</label>
                <input v-model="form.delivery_address" type="text" :placeholder="$t('common.lotIvG42Bis')" class="w-full px-6 py-4 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830]" />
              </div>

              <!-- Change from input to select -->
              <div class="space-y-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ $t('buyer.regionLabel') }}</label>
                <select
                  id="delivery_region"
                  v-model="form.delivery_region"
                  class="w-full px-6 py-4 pr-12 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830] appearance-none cursor-pointer"
                >
                  <option value="" disabled>{{ $t('buyer.regionLabel') }}</option>
                  <option v-for="r in regions" :key="r.value" :value="r.value">{{ r.value }}</option>
                </select>
              </div>

              <div class="space-y-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ $t('buyer.city') }}</label>
                <select
                  id="delivery_city"
                  v-model="form.delivery_city"
                  :disabled="!form.delivery_region"
                  class="w-full px-6 py-4 pr-12 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830] appearance-none cursor-pointer disabled:opacity-50"
                >
                  <option value="" disabled>{{ $t('buyer.city') }}</option>
                  <option v-for="c in availableCities" :key="c.name" :value="c.name">{{ c.name }}</option>
                </select>
              </div>

              <div class="space-y-2 md:col-span-2">
                <label class="text-[10px] font-black text-gray-400 uppercase tracking-widest ml-4">{{ t('buyer.deliveryNotesLabel') }}</label>
                <textarea v-model="form.delivery_notes" :placeholder="$t('common.specifyALandmarkOrAParticularInstruction')" class="w-full px-6 py-4 bg-gray-50 border-none rounded-2xl focus:ring-2 focus:ring-[#10b481]/20 transition-all outline-none font-bold text-[#112830] h-24 resize-none"></textarea>
              </div>
            </div>
          </div>

          <div class="bg-white rounded-[3rem] p-10 border border-gray-100 shadow-sm">
            <h2 class="text-3xl font-black text-[#112830] mb-8 flex items-center gap-4">
              {{ t('buyer.paymentMethodTitle') }}
            </h2>

            <fieldset class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 pb-2">
              <legend class="sr-only">{{ t('buyer.paymentMethodTitle') }}</legend>
              <label
                v-for="method in paymentMethods"
                :key="method.id"
                :for="`payment-method-${method.id}`"
                :class="[
                  'w-full relative border-2 p-4 rounded-[2rem] cursor-pointer transition-all duration-200 ease-out flex flex-col items-center gap-3 group hover:-translate-y-0.5',
                  form.payment_method === method.id ? 'border-[#10b481] bg-[#edf8f3] shadow-lg shadow-[#10b481]/10' : 'border-gray-200 hover:border-gray-300'
                ]"
              >
                <input
                  type="radio"
                  v-model="form.payment_method"
                  :value="method.id"
                  :id="`payment-method-${method.id}`"
                  class="sr-only"
                />
                <div
                  :class="[
                    'flex items-center justify-center w-20 h-20 rounded-3xl transition-all duration-200',
                    form.payment_method === method.id ? 'text-white' : 'text-gray-500'
                  ]"
                >
                  <img v-if="method.logo" :src="method.logo" :alt="method.name" class="max-w-full max-h-full object-contain" />
                </div>
                <div class="text-center">
                  <p class="font-black text-[#112830] text-sm">{{ method.name }}</p>
                  <p class="text-[9px] text-gray-500 font-bold uppercase tracking-widest">{{ method.sub }}</p>
                </div>
                <span v-if="form.payment_method === method.id" class="absolute top-4 right-4 text-[#10b481] text-xl">
                  <i class="bx bxs-check-circle"></i>
                </span>
              </label>
            </fieldset>
          </div>
        </div>

        <!-- Summary & Action -->
        <div class="space-y-6">
          <div class="bg-[#112830] text-white rounded-[3rem] p-10 shadow-xl relative overflow-hidden">
            <h3 class="text-xl font-black mb-8 relative z-10">{{ t('buyer.summaryTitle') }}</h3>
            
            <div class="space-y-6 mb-8 relative z-10">
              <div v-for="item in cart?.items" :key="item.id" class="flex flex-col gap-2 p-4 bg-white/5 rounded-2xl border border-white/10">
                <div class="flex justify-between items-start gap-4">
                  <div class="flex-1 min-w-0">
                    <p class="text-sm font-bold truncate">{{ item.product_name }}</p>
                    <p class="text-[10px] text-white/40 font-bold uppercase tracking-widest">{{ $t('common.p0ArUnit', { p0: item.price }) }}</p>
                  </div>
                  <span class="text-sm font-black whitespace-nowrap">{{ item.subtotal }} Ar</span>
                </div>
                
                <div class="flex items-center justify-between mt-2 pt-2 border-t border-white/5">
                  <div class="flex items-center gap-3">
                    <button @click="updateQuantity(item, -1)" :disabled="item.quantity <= 1" class="w-7 h-7 rounded-lg bg-white/10 flex items-center justify-center hover:bg-[#10b481] disabled:opacity-20 transition-all">
                      <i class="bx bx-minus text-xs"></i>
                    </button>
                    <span class="text-xs font-black w-6 text-center">{{ item.quantity }}</span>
                    <button @click="updateQuantity(item, 1)" class="w-7 h-7 rounded-lg bg-white/10 flex items-center justify-center hover:bg-[#10b481] transition-all">
                      <i class="bx bx-plus text-xs"></i>
                    </button>
                  </div>
                </div>
              </div>
            </div>
            
            <div class="space-y-4 pt-6 border-t border-white/10 relative z-10 mb-8">
              <div class="flex justify-between items-center text-sm">
                <span class="text-white/60 font-bold">{{ t('buyer.subtotal') }}</span>
                <span class="font-black">{{ cart?.total || 0 }} Ar</span>
              </div>
              <div class="flex justify-between items-center text-sm">
                <span class="text-white/60 font-bold">{{ t('buyer.delivery') }}</span>
                <span class="font-black">
                  <template v-if="form.delivery_city">{{ formatAr(deliveryFee) }} Ar</template>
                  <template v-else>—</template>
                </span>
              </div>
              <div class="flex justify-between items-center text-2xl pt-4 border-t border-white/5">
                <span class="font-black">{{ t('buyer.total') }}</span>
                <span class="text-[#10b481] font-black">{{ cart?.total || 0 }} Ar</span>
              </div>
            </div>

            <div v-if="checkoutError" class="mb-6 p-4 bg-rose-500/10 border border-rose-500/20 rounded-2xl flex gap-3 items-center animate-in slide-in-from-top-4">
              <i class="bx bx-error-circle text-rose-500 text-xl"></i>
              <p class="text-[10px] font-black text-rose-400 uppercase tracking-widest leading-tight">{{ checkoutError }}</p>
            </div>

            <button 
              @click="handleCheckout"
              :disabled="loading || !isFormValid"
              class="w-full py-5 bg-[#10b481] hover:bg-white hover:text-[#112830] disabled:bg-white/5 disabled:text-white/20 text-white rounded-2xl font-black text-xs uppercase tracking-widest transition-all mt-4 flex items-center justify-center gap-3 relative z-10"
            >
              <i v-if="loading" class="bx bx-loader-alt animate-spin text-xl"></i>
              <span v-else>{{ t('buyer.confirmAndPay') }}</span>
            </button>

            <!-- Decor -->
            <i class="bx bxs-quote-right absolute top-[-10%] left-[-10%] text-white/5 text-[15rem]"></i>
          </div>

          <div class="p-6 bg-amber-50 rounded-2xl border border-amber-100 flex gap-4">
            <i class="bx bx-info-circle text-2xl text-amber-500"></i>
            <p class="text-[11px] text-amber-700 font-bold leading-relaxed">
              {{ t('buyer.escrowNote') }}
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- Success Modal -->
  </div>
</template>

<script setup lang="ts">
const { t: tr } = useI18n()
import { ref, watch, computed, onMounted } from 'vue';
import { useMarketplace } from '~/composables/useMarketplace';
const localePath = useLocalePath()

const { t } = useI18n();
definePageMeta({ layout: 'dashboard' });

const { cart, fetchCart, checkout, addToCart } = useMarketplace();
const loading = ref(false);
const checkoutError = ref<string | null>(null);

onMounted(() => {
  fetchCart();
});

const form = ref({
  delivery_name: '',
  delivery_phone: '',
  delivery_address: '',
  delivery_city: '',
  delivery_region: '',
  delivery_notes: '',
  payment_method: 'TEST',
  buyer_name: '',
});


///// Default Data
interface City {
  name: string;
  fee: number; //delivery fee
}
interface Region {
  value: string;
  cities: City[];
}

const regions: Region[] = [
  {
    value: 'Analamanga',
    cities: [
      { name: 'Antananarivo', fee: 5000 },
      { name: 'Ambohidratrimo', fee: 7000 },
    ],
  },
  {
    value: 'Vakinankaratra',
    cities: [
      { name: 'Antsirabe', fee: 12000 },
      { name: 'Ambatolampy', fee: 10000 },
    ],
  },
  {
    value: 'Haute Matsiatra',
    cities: [
      { name: 'Fianarantsoa', fee: 18000 },
    ],
  },
];
const availableCities = computed<City[]>(() => {
  const region = regions.find(r => r.value === form.value.delivery_region);
  return region ? region.cities : [];
});

//delivery 0Ar until city selected
const deliveryFee = computed<number>(() => {
  const city = availableCities.value.find(c => c.name === form.value.delivery_city);
  return city ? city.fee : 0;
});

const subtotal = computed<number>(() => Number(cart.value?.total || 0));
const grandTotal = computed<number>(() => subtotal.value + deliveryFee.value);

const formatAr = (n: number) => n.toLocaleString('fr-FR');

//Reset
watch(() => form.value.delivery_region, () => {
  form.value.delivery_city = '';
});


// IMPORTANT :
// - ussdCode doit pointer vers VOTRE propre numéro marchand (jamais un tiers).
// - recipientName / recipientNumber sont affichés en clair pour que l'utilisateur
//   puisse vérifier AVANT d'envoyer, plutôt que de faire confiance uniquement au code.
// - Ces valeurs doivent idéalement venir de votre config backend (numéro marchand
//   par opérateur), pas être codées en dur ici en production.
const paymentMethods = [
  {
    id: 'MVOLA',
    name: 'MVola',
    sub: tr('buyer.mobileMoney'),
    logo: '/payment-logos/mvola.jpg',
    ussdCode: '#111*1*1*[VOTRE_NUMERO_MVOLA]*[MONTANT]#',
    recipientName: 'Yves Aimable',
    recipientNumber: '0345883074',
  },
  {
    id: 'ORANGE_MONEY',
    name: 'Orange Money',
    sub: tr('buyer.mobileMoney'),
    logo: '/payment-logos/orange-money.png',
    ussdCode: '#144*1*[VOTRE_NUMERO_OM]*[MONTANT]#',
    recipientName: 'Yves Aimable',
    recipientNumber: '0326836795',
  },
  {
    id: 'AIRTEL_MONEY',
    name: 'Airtel Money',
    sub: tr('buyer.mobileMoney'),
    logo: '/payment-logos/airtel-money.jpg',
    ussdCode: '#436*1*[VOTRE_NUMERO_AIRTEL]*[MONTANT]#',
    recipientName: 'Yves Aimable',
    recipientNumber: '0339442387',
  },
  { id: 'STRIPE', name: tr('buyer.bankCard'), sub: 'Visa / Mastercard', logo: '/payment-logos/stripe.png' },
];

const updateQuantity = async (item: any, delta: number) => {
  try {
    if (item.quantity + delta < 1) return;
    const productId = typeof item.product === 'object' ? item.product.id : item.product;
    await addToCart(productId, delta);
    await fetchCart();
  } catch (err: any) {
    alert(err.data?.error || t('dashboard.error_save'));
  }
};

const isFormValid = computed(() => {
  return !!(
    form.value.delivery_name &&
    form.value.delivery_phone &&
    form.value.delivery_address &&
    form.value.delivery_city &&
    form.value.delivery_region &&
    (cart.value?.items?.length ?? 0) > 0
  );
});

const handleCheckout = async () => {
  loading.value = true;
  checkoutError.value = null;
  try {
    // Étape 1 — créer la commande
    const checkoutResult = await checkout({
      delivery_name:    form.value.delivery_name,
      delivery_phone:   form.value.delivery_phone,
      delivery_address: form.value.delivery_address,
      delivery_city:    form.value.delivery_city,
      delivery_region:  form.value.delivery_region,
      delivery_notes:   form.value.delivery_notes,
      payment_method:   form.value.payment_method,
      buyer_name:       form.value.delivery_name,
    });

    // Étape 2 — rediriger vers la page de finalisation du paiement
    const firstOrder = checkoutResult.orders?.[0] || checkoutResult;
    if (!firstOrder?.id) {
      throw new Error('Aucune commande n’a été créée.');
    }
    await navigateTo(localePath(`/buyer/payments/checkout/${firstOrder.id}`));
  } catch (err: any) {
    checkoutError.value = err.data?.error || err.data?.detail || t('dashboard.error_save');
  } finally {
    loading.value = false;
  }
};
</script>