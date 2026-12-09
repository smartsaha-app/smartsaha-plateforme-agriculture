<script setup lang="ts">
// Nuxt page: pages/marketplace/login.vue  ->  /marketplace/login
const { t } = useI18n()
const router = useRouter()
const route = useRoute()

const form = reactive({
  email: '',
  password: '',
  remember: false,
})

const showPassword = ref(false)
const loading = ref(false)
const errorMessage = ref('')

const emailInvalid = computed(
  () => form.email.length > 0 && !/^\S+@\S+\.\S+$/.test(form.email),
)
const canSubmit = computed(
  () => form.email && form.password && !emailInvalid.value && !loading.value,
)

async function handleSubmit() {
  if (!canSubmit.value) return
  loading.value = true
  errorMessage.value = ''

  try {
    // TODO: point this at your real auth endpoint
    await $fetch('/api/marketplace/auth/login', {
      method: 'POST',
      body: {
        email: form.email,
        password: form.password,
        remember: form.remember,
      },
    })

    // Go back to where the seller came from, or to the seller dashboard
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/marketplace/dashboard'
    await router.push(redirect)
  } catch (err: any) {
    errorMessage.value =
      err?.statusCode === 401
        ? t('marketplace.login.invalidCredentials')
        : t('marketplace.login.genericError')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen grid lg:grid-cols-2 bg-white">
    <!-- Brand panel -->
    <aside class="relative hidden lg:flex flex-col justify-between bg-emerald-900 text-white p-12 overflow-hidden">
      <div class="absolute -right-24 -bottom-24 w-96 h-96 rounded-full bg-emerald-800/60" aria-hidden="true" />
      <div class="absolute -right-4 bottom-40 w-40 h-40 rounded-full bg-emerald-700/40" aria-hidden="true" />

      <NuxtLink to="/marketplace" class="relative z-10 text-xl font-black tracking-tight">
        {{ $t('marketplace.login.brand') }}
      </NuxtLink>

      <div class="relative z-10 max-w-md">
        <h2 class="text-4xl font-black leading-tight mb-4">
          {{ $t('marketplace.login.panelTitle') }}
        </h2>
        <p class="text-white/70 text-base leading-relaxed">
          {{ $t('marketplace.login.panelText') }}
        </p>
      </div>

      <p class="relative z-10 text-white/50 text-sm">
        {{ $t('marketplace.joinOurNetworkOf500CertifiedFarmers') }}
      </p>
    </aside>

    <!-- Form panel -->
    <main class="flex items-center justify-center px-6 py-12">
      <div class="w-full max-w-sm">
        <NuxtLink
          to="/marketplace"
          class="lg:hidden inline-block mb-8 text-lg font-black tracking-tight text-emerald-900"
        >
          {{ $t('marketplace.login.brand') }}
        </NuxtLink>

        <h1 class="text-3xl font-black text-gray-900 mb-2">
          {{ $t('marketplace.login.title') }}
        </h1>
        <p class="text-gray-500 text-sm mb-8">
          {{ $t('marketplace.login.subtitle') }}
        </p>

        <div
          v-if="errorMessage"
          role="alert"
          class="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {{ errorMessage }}
        </div>

        <form class="space-y-5" novalidate @submit.prevent="handleSubmit">
          <!-- Email -->
          <div>
            <label for="email" class="block text-sm font-semibold text-gray-700 mb-1.5">
              {{ $t('marketplace.login.email') }}
            </label>
            <input
              id="email"
              v-model.trim="form.email"
              type="email"
              autocomplete="email"
              required
              :aria-invalid="emailInvalid"
              :aria-describedby="emailInvalid ? 'email-error' : undefined"
              class="w-full rounded-lg border px-4 py-2.5 text-sm text-gray-900 placeholder-gray-400 outline-none transition focus:ring-2 focus:ring-emerald-600/30"
              :class="emailInvalid ? 'border-red-400 focus:border-red-500' : 'border-gray-300 focus:border-emerald-600'"
              :placeholder="$t('marketplace.login.emailPlaceholder')"
            />
            <p v-if="emailInvalid" id="email-error" class="mt-1.5 text-xs text-red-600">
              {{ $t('marketplace.login.emailInvalid') }}
            </p>
          </div>

          <!-- Password -->
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <label for="password" class="block text-sm font-semibold text-gray-700">
                {{ $t('marketplace.login.password') }}
              </label>
              <NuxtLink
                to="/marketplace/forgot-password"
                class="text-xs font-medium text-emerald-700 hover:text-emerald-900 hover:underline"
              >
                {{ $t('marketplace.login.forgotPassword') }}
              </NuxtLink>
            </div>
            <div class="relative">
              <input
                id="password"
                v-model="form.password"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="current-password"
                required
                class="w-full rounded-lg border border-gray-300 px-4 py-2.5 pr-16 text-sm text-gray-900 outline-none transition focus:border-emerald-600 focus:ring-2 focus:ring-emerald-600/30"
              />
              <button
                type="button"
                class="absolute inset-y-0 right-0 px-4 text-xs font-semibold text-gray-500 hover:text-gray-800"
                :aria-pressed="showPassword"
                @click="showPassword = !showPassword"
              >
                {{ showPassword ? $t('marketplace.login.hide') : $t('marketplace.login.show') }}
              </button>
            </div>
          </div>

          <!-- Remember me -->
          <label class="flex items-center gap-2 text-sm text-gray-600 cursor-pointer select-none">
            <input
              v-model="form.remember"
              type="checkbox"
              class="h-4 w-4 rounded border-gray-300 text-emerald-700 focus:ring-emerald-600"
            />
            {{ $t('marketplace.login.remember') }}
          </label>

          <!-- Submit -->
          <button
            type="submit"
            :disabled="!canSubmit"
            class="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-800 px-4 py-3 text-sm font-bold text-white transition hover:bg-emerald-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <svg
              v-if="loading"
              class="h-4 w-4 animate-spin"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
              <path class="opacity-90" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
            </svg>
            {{ loading ? $t('marketplace.login.signingIn') : $t('marketplace.login.signIn') }}
          </button>
        </form>

        <p class="mt-8 text-center text-sm text-gray-500">
          {{ $t('marketplace.login.noAccount') }}
          <NuxtLink
            to="/marketplace/register"
            class="font-semibold text-emerald-700 hover:text-emerald-900 hover:underline"
          >
            {{ $t('marketplace.login.createAccount') }}
          </NuxtLink>
        </p>
      </div>
    </main>
  </div>
</template>