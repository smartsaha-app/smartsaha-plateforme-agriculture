<template>
  <div class="relative flex flex-col p-10 h-full overflow-hidden">
    <div
      v-if="isMounted"
      ref="chatContainer"
      class="flex-1 overflow-y-auto px-3 sm:px-32 pt-4 pb-28 space-y-3 scroll-behavior-smooth"
    >
      <div
        v-for="(msg, index) in messages"
        :key="index"
        class="flex"
        :class="msg.sender === 'user' ? 'justify-end' : 'justify-start'"
      >
        <div
          :class="[
            'px-4 py-2 rounded-lg max-w-xs sm:max-w-sm md:max-w-md lg:max-w-lg shadow-sm',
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

      <div v-if="isLoading" class="flex justify-start">
        <div
          class="bg-white text-gray-800 px-4 py-2 rounded-lg shadow-sm flex items-center border border-gray-100"
        >
          <span class="typing-dots flex space-x-1">
            <span
              class="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
            ></span>
            <span
              class="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-150"
            ></span>
            <span
              class="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-300"
            ></span>
          </span>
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

    <div
      v-if="showWelcome && messages.length === 0"
      class="absolute inset-0 flex flex-col items-center justify-center text-center space-y-6 pointer-events-none px-4 sm:px-24"
    >
      <h1
        class="text-2xl sm:text-4xl md:text-5xl font-extrabold text-[#112830] animate-fade-in"
      >
        {{ $t('sharedAssistantAssistantuser.helloIMSesilyAiYourAgronomyAssistantAskM') }}
      </h1>
      <div
        class="flex flex-wrap gap-2 sm:gap-3 justify-center pointer-events-auto"
      >
        <button
          v-for="(q, i) in suggestedQuestions"
          :key="i"
          @click="askSuggestedQuestion(q)"
          class="px-3 sm:px-4 py-2 text-sm sm:text-base bg-white border rounded-full shadow hover:bg-gray-50 transition"
        >
          {{ q }}
        </button>
      </div>
    </div>

    <div
      ref="footer"
      class="fixed bottom-10 left-1/2 p-2 -translate-x-1/2 max-w-[800px] w-full bg-[#112830] rounded-xl border border-gray-700 shadow-2xl flex items-center gap-2 z-20 mx-4"
    >
      <input
        v-model="inputMessage"
          :disabled="isUsedUp"
        @keyup.enter="sendMessage()"
        type="text"
        :placeholder="$t('sharedAssistantAssistantuser.askYourQuestion')"
        class="bg-transparent text-white flex-1 p-3 text-sm outline-none"
      />
      <button
        @click="sendMessage()"
        :disabled="!inputMessage.trim() || isLoading || isUsedUp"
        class="bg-[#10b481] text-white rounded-lg p-2 px-4 hover:bg-[#0d946b] transition flex items-center justify-center disabled:opacity-50 disabled:cursor-not-allowed"
      >
        <i class="bx bx-up-arrow-alt text-xl"></i>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
const { t: tr } = useI18n()
import { ref, nextTick, onMounted } from "vue";
import { useApi } from "~/composables/useApi";
import { renderMarkdown, renderUserText, describeError, useSlowHint, useSesilyQuota } from "~/composables/useSesilyChat";

const { apiFetch } = useApi();
const messages = ref<any[]>([]);
const inputMessage = ref("");
const chatContainer = ref<HTMLElement | null>(null);
const footer = ref<HTMLElement | null>(null);
const isLoading = ref(false);
const isSlow = useSlowHint(isLoading);
const localePath = useLocalePath();
const { quota, isFree, isUsedUp, upgradePath, update: updateQuota, refresh: refreshQuota } = useSesilyQuota();
onMounted(refreshQuota);
// Conversation côté serveur : renvoyée à chaque message pour garder le contexte.
const sessionId = ref<string | null>(null);
const showWelcome = ref(true);
const suggestedQuestions = ref([
  tr('sharedAssistantAssistantuser.howDoIPlantMaize'),
  tr('sharedAssistantAssistantuser.howDoIRecogniseAPlantDisease'),
  tr('sharedAssistantAssistantuser.whatAreTheSignsOfNutrientDeficiency'),
  tr('sharedAssistantAssistantuser.howCanIImproveSoilFertility'),
  tr('sharedAssistantAssistantuser.howDoIProtectMyPlantsFromInsects'),
  tr('sharedAssistantAssistantuser.whatAreTheBestFertilisersForCassava'),
  tr('sharedAssistantAssistantuser.howDoIRotateCrops'),
  tr('sharedAssistantAssistantuser.howCanITellIfAPlantNeedsWater'),
]);

const isMounted = ref(false);

onMounted(() => {
  isMounted.value = true;
});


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
      text: tr('sharedAssistantAssistantuser.helloIMSesilyAiYourFarmingAssistantHowCa'),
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
      method: 'POST',
      body: { 
        question: userMessage,
        session_id: sessionId.value,
        parcel_id: null,
        crop_name: null,
        user_modules: {}
      },
    });
    updateQuota(res);
    if (res.session_id) sessionId.value = res.session_id;
    messages.value.push({
      sender: "ai",
      text: res.answer || tr('sharedAssistantAssistantuser.noResponseAvailable'),
    });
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
  }

  await nextTick();
  chatContainer.value?.scrollTo({
    top: chatContainer.value.scrollHeight,
    behavior: "smooth",
  });
}

function askSuggestedQuestion(question: string) {
  inputMessage.value = question;
  sendMessage();
}
</script>

<style scoped>
.typing-dots span {
  display: inline-block;
  animation: bounce 0.6s infinite alternate;
}
.typing-dots span.delay-150 {
  animation-delay: 0.15s;
}
.typing-dots span.delay-300 {
  animation-delay: 0.3s;
}
@keyframes bounce {
  from {
    transform: translateY(0);
    opacity: 0.3;
  }
  to {
    transform: translateY(-6px);
    opacity: 1;
  }
}
@keyframes fade-in {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.animate-fade-in {
  animation: fade-in 0.6s ease-out forwards;
}

.scroll-behavior-smooth {
  scroll-behavior: smooth;
}
</style>
