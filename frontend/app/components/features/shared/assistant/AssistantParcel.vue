<template>
  <div class="relative flex flex-col h-full bg-gray-50 overflow-hidden">
    <!-- Header with Back Button (Specific to Parcel view) -->
    <div class="absolute top-4 right-4 z-50">
      <button
        @click="$router.back()"
        class="flex items-center justify-center w-10 h-10 bg-white/80 backdrop-blur-md rounded-full shadow-lg hover:bg-white transition-all duration-300 border border-gray-100"
      >
        <i class="bx bx-x text-2xl text-gray-800"></i>
      </button>
    </div>

    <!-- Chat Messages Container -->
    <div
      ref="chatContainer"
      class="flex-1 overflow-y-auto p-4 sm:px-12 md:px-24 space-y-4 pt-16 pb-64 scroll-behavior-smooth"
    >
      <div
        v-for="(msg, index) in messages"
        :key="index"
        class="flex"
        :class="msg.sender === 'user' ? 'justify-end' : 'justify-start'"
      >
        <div
          :class="[
            'px-5 py-3 rounded-2xl max-w-2xl break-words shadow-sm',
            msg.sender === 'user'
              ? 'bg-[#10b481] text-white rounded-br-none'
              : 'bg-white text-gray-800 rounded-bl-none border border-gray-100',
          ]"
        >
          <template v-if="msg.error">
            <div class="flex items-start gap-2 text-rose-700">
              <i class="bx bx-error-circle text-lg flex-shrink-0"></i>
              <span>{{ msg.text }}</span>
            </div>
            <button
              v-if="msg.retryable"
              @click="sendMessage(msg)"
              :disabled="isLoading"
              class="mt-2 inline-flex items-center gap-1 px-3 py-1 rounded-lg border border-rose-200 text-rose-700 text-xs font-bold hover:bg-rose-600 hover:text-white transition disabled:opacity-50"
            >
              <i class="bx bx-refresh text-base"></i>{{ $t('sesilyChat.retry') }}
            </button>
            <NuxtLink v-if="msg.upgrade" :to="localePath(upgradePath)" class="mt-2 ml-1 inline-flex items-center gap-1 px-3 py-1 rounded-lg border border-emerald-200 text-emerald-700 text-xs font-bold hover:bg-emerald-600 hover:text-white transition">
              <i class="bx bx-crown text-base"></i>{{ $t('sesilyChat.upgrade') }}
            </NuxtLink>
          </template>
          <div v-else-if="msg.sender === 'ai'" class="sesily-md" v-html="renderMarkdown(msg.text)"></div>
          <span v-else v-html="renderUserText(msg.text)"></span>
        </div>
      </div>

      <!-- Typing Indicator -->
      <div v-if="isLoading" class="flex justify-start">
        <div class="bg-white px-5 py-3 rounded-2xl shadow-sm border border-gray-100 flex items-center gap-2">
          <div class="flex gap-1">
            <span class="w-1.5 h-1.5 bg-[#10b481] rounded-full animate-bounce [animation-delay:-0.3s]"></span>
            <span class="w-1.5 h-1.5 bg-[#10b481] rounded-full animate-bounce [animation-delay:-0.15s]"></span>
            <span class="w-1.5 h-1.5 bg-[#10b481] rounded-full animate-bounce"></span>
          </div>
        </div>
      </div>
      <p v-if="isLoading && isSlow" class="text-xs text-gray-500 max-w-sm pl-1">{{ $t('sesilyChat.slow') }}</p>
      <div v-if="isFree && quota" class="flex justify-center">
        <div class="inline-flex items-center gap-2 flex-wrap justify-center px-4 py-2 rounded-full text-xs font-semibold"
             :class="isUsedUp ? 'bg-amber-50 text-amber-700 border border-amber-200' : 'bg-gray-100 text-gray-500'">
          <i class="bx bx-crown"></i>
          <span>{{ isUsedUp ? $t('sesilyChat.freeUsedUp') : $t('sesilyChat.freeLeft', { n: quota.remaining }) }}</span>
          <NuxtLink :to="localePath(upgradePath)" class="font-black text-[#10b481] hover:underline">{{ $t('sesilyChat.upgrade') }}</NuxtLink>
        </div>
      </div>
    </div>

    <!-- Welcome Message -->
    <div
      v-if="showWelcome && messages.length === 0"
      class="absolute inset-0 flex flex-col items-center justify-center text-center p-8 pointer-events-none"
    >
      <h1 class="text-4xl md:text-5xl font-black text-[#112830] leading-tight animate-fade-in max-w-3xl">
        {{ $t('sharedAssistantAssistantparcel.iAm') }} <span class="text-[#10b481]">Sesily AI</span>{{ $t('sharedAssistantAssistantparcel.yourAgronomyAssistant') }} <br />
        <span class="text-gray-400 text-3xl font-bold">{{ $t('sharedAssistantAssistantparcel.askMeYourQuestionsAboutThisParcel') }}</span>
      </h1>
    </div>

    <!-- Context/Modules Selector -->
    <div class="absolute left-0 right-0 bottom-24 p-4 bg-white/80 backdrop-blur-lg border-t border-gray-100 shadow-[0_-10px_20px_-5px_rgba(0,0,0,0.05)] flex flex-wrap justify-center gap-2 z-10 transition-all">
      <label
        v-for="module in modulesList"
        :key="module"
        class="flex items-center gap-2 px-3 py-1.5 rounded-full cursor-pointer transition-all border"
        :class="selectedModules.includes(module) ? 'bg-[#10b481] border-[#10b481] text-white' : 'bg-white border-gray-200 text-gray-600 hover:border-[#10b481]'"
      >
        <input
          type="checkbox"
          v-model="selectedModules"
          :value="module"
          class="hidden"
        />
        <i v-if="selectedModules.includes(module)" class="bx bx-check-circle text-sm"></i>
        <span class="text-xs font-bold uppercase tracking-wider">{{ module }}</span>
      </label>
    </div>

    <!-- Input Bar -->
    <div class="absolute left-0 right-0 bottom-0 p-4 bg-white border-t border-gray-100 shadow-2xl flex items-center justify-center z-20">
      <div class="max-w-4xl w-full flex items-center bg-gray-50 rounded-2xl border border-gray-200 p-1 focus-within:border-[#10b481] focus-within:ring-4 focus-within:ring-[#10b481]/5 transition-all">
        <input
          v-model="inputMessage"
          :disabled="isUsedUp"
          @keyup.enter="sendMessage()"
          type="text"
          :placeholder="$t('sharedAssistantAssistantparcel.writeAMessageToSesilyAi')"
          class="flex-1 p-3 bg-transparent text-gray-800 placeholder-gray-400 outline-none font-medium"
        />
        <button
          @click="sendMessage()"
          :disabled="!inputMessage.trim() || isLoading || isUsedUp"
          class="bg-[#112830] text-white p-3 rounded-xl hover:bg-black transition-all flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed group"
        >
          <i class="bx bx-up-arrow-alt text-2xl group-hover:scale-110 transition-transform"></i>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
const { t: tr } = useI18n()
import { ref, nextTick, onMounted } from "vue";
import { useApi } from "~/composables/useApi";
import { renderMarkdown, renderUserText, describeError, useSlowHint, useSesilyQuota } from "~/composables/useSesilyChat";

const props = defineProps<{
  parcelId: string | string[];
}>();

const { apiFetch } = useApi();

const messages = ref<any[]>([]);
const inputMessage = ref("");
const chatContainer = ref<HTMLElement | null>(null);
const isLoading = ref(false);
const isSlow = useSlowHint(isLoading);
const localePath = useLocalePath();
const { quota, isFree, isUsedUp, upgradePath, update: updateQuota, refresh: refreshQuota } = useSesilyQuota();
onMounted(refreshQuota);
// Conversation côté serveur : renvoyée à chaque message pour garder le contexte.
const sessionId = ref<string | null>(null);
const showWelcome = ref(true);

const modulesList = [
  "Parcelle",
  "Sol",
  tr('dashboard.tasks'),
  "Culture",
  tr('dashboard.weather'),
  "Rendement",
];
const selectedModules = ref<string[]>(["Parcelle", "Culture", tr('dashboard.weather')]);


function buildModulesPayload() {
  const payload: Record<string, boolean> = {};
  modulesList.forEach((module) => {
    payload[module] = selectedModules.value.includes(module);
  });
  return payload;
}

// `failed` : bulle d'erreur dont on renvoie la question (bouton Réessayer).
async function sendMessage(failed?: any) {
  if (isLoading.value) return;
  if (failed) {
    messages.value = messages.value.filter((m) => m !== failed);
    return askSesily(failed.retryText);
  }
  if (!inputMessage.value.trim()) return;

  if (showWelcome.value) {
    messages.value.push({
      sender: "ai",
      text: tr('sharedAssistantAssistantparcel.helloIMSesilyAiYourAgronomyAssistantIMRe'),
    });
    showWelcome.value = false;
  }

  const userMessage = inputMessage.value;
  messages.value.push({ sender: "user", text: userMessage });
  inputMessage.value = "";
  return askSesily(userMessage);
}

async function askSesily(userMessage: string) {
  isLoading.value = true; // avant tout await : bloque un double envoi
  await nextTick();
  chatContainer.value?.scrollTo({
    top: chatContainer.value.scrollHeight,
    behavior: "smooth",
  });

  try {
    const res: any = await apiFetch('/api/v2/smart-assistant/', {
      method: "POST",
      body: {
        question: userMessage,
        session_id: sessionId.value, // On reste en continu sur cette vue spécialisée
        parcel_id: props.parcelId,
        crop_name: null,
        user_modules: buildModulesPayload(),
      },
    });

    updateQuota(res);
    if (res.session_id) sessionId.value = res.session_id;
    messages.value.push({ sender: "ai", text: res.answer || tr('sharedAssistantAssistantparcel.sorryICouldnTGetAResponse') });
  } catch (err: any) {
    updateQuota(err);
    const e = describeError(err, tr);
    // La conversation a pu être créée avant l'échec : on la garde pour la suite.
    if (e.sessionId && !sessionId.value) sessionId.value = e.sessionId;
    messages.value.push({
      sender: "ai", error: true, text: e.text,
      retryable: e.retryable, retryText: userMessage, upgrade: e.upgrade,
    });
  } finally {
    isLoading.value = false;
    await nextTick();
    chatContainer.value?.scrollTo({
      top: chatContainer.value.scrollHeight,
      behavior: "smooth",
    });
  }
}
</script>

<style scoped>
.scroll-behavior-smooth {
  scroll-behavior: smooth;
}

@keyframes fade-in {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.animate-fade-in {
  animation: fade-in 1s cubic-bezier(0.2, 0.8, 0.2, 1) forwards;
}

::-webkit-scrollbar {
  width: 6px;
}
::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 10px;
}
</style>
