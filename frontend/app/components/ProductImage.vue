<template>
    <img v-if="src && !failed" :src="src" :alt="alt" @error="failed = true"
      class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500" />
  
    <div v-else
      class="w-full h-full flex flex-col items-center justify-center gap-2 bg-gradient-to-br from-gray-50 to-gray-100">
      <i class="bx bx-image text-5xl text-gray-300 group-hover:scale-110 transition-transform duration-500"></i>
      <span class="text-[9px] font-black text-gray-400 uppercase tracking-widest">{{ label || 'Général' }}</span>
    </div>
  </template>
  
  <script setup lang="ts">
  const props = defineProps<{ src?: string | null; alt?: string; label?: string }>();
  
  const failed = ref(false);
  // Retry if the image URL changes
  watch(() => props.src, () => (failed.value = false));
  </script>