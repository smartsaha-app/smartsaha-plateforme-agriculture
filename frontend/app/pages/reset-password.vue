<template>
  <div class="min-h-screen bg-[#f9f9f9] flex flex-col items-center justify-center p-6 relative">

    <!-- Logo -->
    <div class="absolute top-6 left-6 md:top-8 md:left-8 flex items-center gap-3">
      <img
        src="/logo.png"
        :alt="$t('common.smartsahaLogo')"
        class="w-10 h-10 object-contain"
      />
      <div class="flex flex-col text-left">
        <h1 class="text-md font-bold text-[#112830]">Smartsaha</h1>
        <p class="text-gray-500 text-xs">{{ $t("auth.slogan") }}</p>
      </div>
    </div>

    <div class="w-full max-w-md bg-white rounded-2xl shadow-xl border border-gray-100 p-8 relative z-10 mt-12 md:mt-0">

      <!-- ÉTAPE 1: Demande par Email -->
      <div v-if="step === 1">
        <header class="mb-8 text-center">
          <h1 class="text-2xl font-black text-[#112830]">{{ t('resetMdpTittle') }}</h1>
          <p class="mt-2 text-sm text-gray-500">{{ t('resetText') }}</p>
        </header>

        <form @submit.prevent="onEmailSubmit" novalidate>
          <label for="email" class="text-gray-700 text-sm font-medium mb-1">{{ t('email') }}</label>
          <div class="mt-1 relative">
            <input
              id="email"
              v-model="email"
              :aria-invalid="!!errorMessage || !isEmailValid"
              type="email"
              placeholder="nom@exemple.com"
              class="appearance-none block w-full px-4 py-3 border rounded shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-[#10b481] transition disabled:opacity-60"
              :disabled="loading"
              required
            />
          </div>

          <p v-if="validationTouched && !isEmailValid" class="mt-2 text-sm text-red-600">{{ t('resetLabel') }}</p>
          <p v-if="errorMessage" class="mt-2 text-sm text-red-600">{{ errorMessage }}</p>

          <button
            type="submit"
            :disabled="!isEmailValid || loading"
            class="mt-6 w-full inline-flex items-center justify-center gap-2 rounded px-4 py-3 bg-[#10b481] text-white font-medium hover:bg-[#0da06a] focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-green-500 disabled:opacity-60 transition-colors"
          >
            <svg v-if="loading" class="w-5 h-5 animate-spin" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-opacity="0.25" stroke-width="4"></circle>
              <path d="M22 12a10 10 0 00-10-10" stroke="currentColor" stroke-width="4" stroke-linecap="round"></path>
            </svg>

            <span v-if="!loading">{{ t('resetBtn') }}</span>
          </button>
        </form>
      </div>

      <!-- ÉTAPE 2: Saisie OTP et Nouveau Mot de Passe -->
      <div v-else-if="step === 2">
        <header class="mb-8 text-center">
          <h1 class="text-2xl font-black text-[#112830]">{{ $t("resetPassword.newPassword") }}</h1>
          <p class="mt-2 text-sm text-gray-500">{{ $t("resetPassword.otpSent", { email: email }) }}</p>
          <p class="mt-1 text-xs text-gray-400">
            <template v-if="expiresIn > 0">
              {{ $t('resetPassword.validFor') }}
              <span class="font-bold text-[#112830]">{{ formatTime(expiresIn) }}</span>
            </template>
            <span v-else class="text-red-500 font-semibold">{{ $t('resetPassword.codeExpired') }}</span>
          </p>
        </header>

        <form @submit.prevent="onResetSubmit" novalidate v-if="!success">
          <div class="space-y-4">
            <div>
              <label for="otp" class="text-gray-700 text-sm font-medium mb-1">{{ $t("resetPassword.verificationCode") }}</label>
              <div class="mt-1 relative">
                <input
                  id="otp"
                  v-model="code"
                  type="text"
                  placeholder="123456"
                  maxlength="6"
                  class="appearance-none block w-full px-4 py-3 border rounded shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-[#10b481] text-center tracking-widest text-lg font-bold transition disabled:opacity-60"
                  :disabled="loading"
                  required
                />
              </div>
            </div>

            <div>
              <label for="new_password" class="text-gray-700 text-sm font-medium mb-1">{{ $t("resetPassword.newPassword") }}</label>
              <div class="mt-1 relative">
                <input
                  id="new_password"
                  v-model="newPassword"
                  type="password"
                  placeholder="********"
                  class="appearance-none block w-full px-4 py-3 border rounded shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-[#10b481] transition disabled:opacity-60"
                  :disabled="loading"
                  required
                />
              </div>
            </div>

            <div>
              <label for="confirm_password" class="text-gray-700 text-sm font-medium mb-1">{{ $t("resetPassword.confirmPassword") }}</label>
              <div class="mt-1 relative">
                <input
                  id="confirm_password"
                  v-model="confirmPassword"
                  type="password"
                  placeholder="********"
                  class="appearance-none block w-full px-4 py-3 border rounded shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-[#10b481] transition disabled:opacity-60"
                  :disabled="loading"
                  required
                />
              </div>
            </div>
          </div>

          <p v-if="errorMessage" class="mt-4 text-sm text-red-600 text-center">{{ errorMessage }}</p>
          <p v-if="infoMessage" class="mt-4 text-sm text-green-600 text-center">{{ infoMessage }}</p>

          <button
            type="submit"
            :disabled="loading || !isResetValid"
            class="mt-6 w-full inline-flex items-center justify-center gap-2 rounded px-4 py-3 bg-[#10b481] text-white font-medium hover:bg-[#0da06a] focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-green-500 disabled:opacity-60 transition-colors"
          >
            <svg v-if="loading" class="w-5 h-5 animate-spin" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-opacity="0.25" stroke-width="4"></circle>
              <path d="M22 12a10 10 0 00-10-10" stroke="currentColor" stroke-width="4" stroke-linecap="round"></path>
            </svg>

            <span v-if="!loading">{{ $t("resetPassword.savePassword") }}</span>
          </button>

          <button
            type="button"
            @click="resendCode"
            :disabled="!canResend"
            class="mt-3 w-full text-sm font-bold text-[#10b481] hover:underline disabled:text-gray-400 disabled:no-underline disabled:cursor-not-allowed transition-colors"
          >
            <template v-if="resendIn > 0">
              {{ $t('resetPassword.resendIn', { seconds: resendIn }) }}
            </template>
            <template v-else>{{ $t('resetPassword.resendCode') }}</template>
          </button>
        </form>

        <div v-if="success" class="mt-6 p-4 rounded-lg bg-green-50 border border-green-100 text-green-800 text-sm text-center">
          {{ $t("resetPassword.successMsg") }}
        </div>
      </div>

      <div class="mt-8 text-center text-sm text-gray-500" v-if="!success">
        <NuxtLink :to="localePath('/login')" class="text-[#10b481] hover:underline font-bold flex items-center justify-center gap-1">
          <i class='bx bx-arrow-back'></i> {{ t('return') }}
        </NuxtLink>
      </div>

    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { useApi } from "~/composables/useApi";
const localePath = useLocalePath()

const { t: nuxtT } = useI18n();
const t = (key: string, defaultText: string = '') => {
  const text = nuxtT(`dashboard.${key}`);
  return text.startsWith('dashboard.') ? defaultText || text : text;
};

const router = useRouter()
const { apiFetch } = useApi()

// ── State ──
const step = ref(1)

const email = ref('')
const code = ref('')
const newPassword = ref('')
const confirmPassword = ref('')

const loading = ref(false)
const success = ref(false)
const errorMessage = ref('')
const infoMessage = ref('')
const validationTouched = ref(false)

// ── Timers / limites ──
const expiresIn = ref(0)        // secondes restantes avant expiration du code
const resendIn = ref(0)         // secondes restantes avant de pouvoir renvoyer
const attemptsLeft = ref<number | null>(null)
const locked = ref(false)       // trop d'essais : il faut redemander un code
let timer: ReturnType<typeof setInterval> | null = null

const formatTime = (s: number) => {
  const m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}`
}

const startTimers = (expires: number, resend: number) => {
  expiresIn.value = expires
  resendIn.value = resend
  attemptsLeft.value = null
  locked.value = false

  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    if (expiresIn.value > 0) expiresIn.value--
    if (resendIn.value > 0) resendIn.value--
    if (expiresIn.value === 0 && resendIn.value === 0 && timer) {
      clearInterval(timer)
      timer = null
    }
  }, 1000)
}

onBeforeUnmount(() => { if (timer) clearInterval(timer) })

// ── Computed ──
const isEmailValid = computed(() => {
  const re = /^\S+@\S+\.\S+$/
  return re.test(email.value.trim())
})

const isResetValid = computed(() => {
  return (
    code.value.length === 6 &&
    newPassword.value.length >= 8 &&
    newPassword.value === confirmPassword.value &&
    expiresIn.value > 0 &&
    !locked.value
  )
})

const canResend = computed(() => resendIn.value === 0 && !loading.value && !success.value)

// ── Actions ──
// Appelle l'API et renvoie true si le code a bien été envoyé
const requestCode = async (): Promise<boolean> => {
  errorMessage.value = ''
  infoMessage.value = ''
  loading.value = true

  try {
    const res: any = await apiFetch('/api/forgot-password/', {
      method: 'POST',
      body: { email: email.value.trim() }
    })
    startTimers(res.expires_in ?? 1800, res.resend_in ?? 60)
    return true
  } catch (err: any) {
    switch (err?.data?.error) {
      case 'EMAIL_NOT_FOUND':
        errorMessage.value = nuxtT('auth.emailNotFound'); break
      case 'ACCOUNT_INACTIVE':
        errorMessage.value = nuxtT('auth.accountInactive'); break
      case 'EMAIL_REQUIRED':
        errorMessage.value = nuxtT('auth.fillFields'); break
      case 'TOO_MANY_REQUESTS':
        resendIn.value = err.data.retry_after ?? 60   // resynchronise le compte à rebours
        errorMessage.value = nuxtT('resetPassword.waitBeforeResend', { seconds: resendIn.value })
        break
      default:
        errorMessage.value = nuxtT('resetPassword.networkError')
    }
    return false
  } finally {
    loading.value = false
  }
}

const onEmailSubmit = async () => {
  validationTouched.value = true
  if (!isEmailValid.value) return
  if (await requestCode()) step.value = 2
}

const resendCode = async () => {
  if (!canResend.value) return
  code.value = ''
  if (await requestCode()) {
    infoMessage.value = nuxtT('resetPassword.codeResent')
  }
}

const onResetSubmit = async () => {
  errorMessage.value = ''
  infoMessage.value = ''

  if (newPassword.value !== confirmPassword.value) {
    errorMessage.value = nuxtT('resetPassword.passwordsDontMatch')
    return
  }

  if (newPassword.value.length < 8) {
    errorMessage.value = nuxtT('resetPassword.passwordTooShort')
    return
  }

  loading.value = true

  try {
    await apiFetch(`/api/reset-password/`, {
      method: 'POST',
      body: {
        email: email.value.trim(),
        code: code.value.trim(),
        new_password: newPassword.value,
        confirm_password: confirmPassword.value
      }
    })

    success.value = true
    setTimeout(() => {
      router.push(localePath('/login'))
    }, 3000)
  } catch (err: any) {
    switch (err?.data?.error) {
      case 'CODE_INVALID':
        attemptsLeft.value = err.data.attempts_left
        errorMessage.value = nuxtT('resetPassword.invalidCode', { count: err.data.attempts_left })
        break
      case 'TOO_MANY_ATTEMPTS':
        locked.value = true
        attemptsLeft.value = 0
        errorMessage.value = nuxtT('resetPassword.tooManyAttempts')
        break
      case 'CODE_EXPIRED':
        expiresIn.value = 0
        errorMessage.value = nuxtT('resetPassword.codeExpired')
        break
      default:
        errorMessage.value = err?.data?.error || nuxtT('resetPassword.codeExpired')
    }
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
body { font-family: Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial }
</style>