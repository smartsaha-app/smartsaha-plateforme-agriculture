<template>
  <div class="p-8 bg-[#f8fafc] min-h-screen font-sans">

    <!-- ===== HEADER ===== -->
    <PageHeader :title="parcelData.name || 'Parcelle'">
      <template #subtitle>
        <i class="bx bx-info-circle"></i>
        {{ $t('farmerParcelsShowId.fullViewOfAgronomicAndClimateData') }}
      </template>
      <template #breadcrumb>
        <NuxtLink :to="localePath('/farmer/dashboard')" class="flex items-center gap-1 hover:text-[#10b481] transition-colors">
          <i class="bx bx-home text-sm"></i>
          <span>{{ $t('dashboard.home') }}</span>
        </NuxtLink>
        <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
        <NuxtLink :to="localePath('/farmer/parcels')" class="hover:text-[#10b481] transition-colors">{{ $t('dashboard.parcels') }}</NuxtLink>
        <i class="bx bx-chevron-right text-gray-300 text-xs"></i>
        <span class="text-[#10b481]">{{ parcelData.name || 'Détails' }}</span>
      </template>
    </PageHeader>
    

    <!-- ===== BOTTOM LAYOUT: GESTION DES PLANTATIONS ===== -->
    <div class="pb-10">
      <!-- Gestion des cultures & plantations -->
      <div class="bg-white rounded-[24px] p-7 shadow-sm border border-gray-100/50">
        <div class="flex flex-col sm:flex-row justify-between sm:items-center gap-4 mb-6">
          <div>
            <h3 class="text-[15px] font-medium text-gray-900">{{ $t('farmerParcelsShowId.cropPlantingManagement') }}</h3>
            <p class="text-[12px] text-gray-400">{{ $t('farmerParcelsShowId.trackAndManageThisParcelSCropHistory') }}</p>
          </div>
          <NuxtLink :to="localePath(`/farmer/parcels/crops/create?parcel=${fieldIdParam}`)" class="flex items-center gap-2 px-5 py-2.5 bg-[#013b28] text-white rounded-xl text-[13px] font-medium hover:bg-[#022c22] transition-colors shadow-sm self-start sm:self-auto">
            <i class="bx bx-plus text-base"></i>
            {{ $t('dashboard.newcrop') }}
          </NuxtLink>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left border-collapse min-w-[600px]">
            <thead>
              <tr class="bg-gray-50/50">
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100">{{ $t('dashboard.crop') }}</th>
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100">{{ $t('farmerParcelsShowId.allocatedArea') }}</th>
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100">{{ $t('dashboard.plantingDate') }}</th>
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100">{{ $t('dashboard.harvestDate') }}</th>
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100">{{ $t('dashboard.status') }}</th>
                <th class="px-5 py-3 text-[10px] font-bold text-gray-400 uppercase tracking-widest border-b border-gray-100 text-right">{{ $t('dashboard.thactions') }}</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-50/80">
              <tr v-for="crop in parcelCropsFromFullData" :key="crop.parcel_crop_id" class="hover:bg-gray-50/30 transition-colors">
                <td class="px-5 py-4">
                  <div class="flex items-center gap-3">
                    <div class="w-8 h-8 bg-emerald-50 rounded-lg flex items-center justify-center text-emerald-600 text-sm">
                      <i class="bx bxs-leaf"></i>
                    </div>
                    <span class="text-[13px] font-semibold text-gray-900">{{ crop.crop?.name }}</span>
                  </div>
                </td>
                <td class="px-5 py-4 text-[13px] text-gray-600 font-medium">
                  {{ crop.area }} m²
                </td>
                <td class="px-5 py-4 text-[13px] text-gray-500">
                  {{ crop.planting_date ? formatDate(crop.planting_date) : 'N/A' }}
                </td>
                <td class="px-5 py-4 text-[13px] text-gray-500">
                  {{ crop.harvest_date ? formatDate(crop.harvest_date) : 'Non planifiée' }}
                </td>
                <td class="px-5 py-4">
                  <span :class="[
                    'px-2.5 py-1 rounded-full text-[11px] font-bold uppercase tracking-wider',
                    crop.status?.toLowerCase() === 'harvested' || crop.status?.toLowerCase() === 'récolté' ? 'bg-gray-100 text-gray-500' :
                    crop.status?.toLowerCase() === 'active' || crop.status?.toLowerCase() === 'en cours' ? 'bg-emerald-50 text-emerald-700 border border-emerald-100' :
                    'bg-amber-50 text-amber-700 border border-amber-100'
                  ]">
                    {{ crop.status || 'En cours' }}
                  </span>
                </td>
                <td class="px-5 py-4 text-right">
                  <div class="flex items-center justify-end gap-3 text-gray-500">
                    <NuxtLink :to="localePath(`/farmer/parcels/crops/show/${crop.parcel_crop_id}`)" class="hover:text-[#013b28] transition-colors p-1" :title="$t('buyer.viewDetails')">
                      <i class="bx bx-show text-base"></i>
                    </NuxtLink>
                    <NuxtLink :to="localePath(`/farmer/parcels/crops/edit/${crop.parcel_crop_id}`)" class="hover:text-emerald-600 transition-colors p-1" :title="$t('dashboard.edit')">
                      <i class="bx bx-pencil text-base"></i>
                    </NuxtLink>
                    <button @click="confirmDeleteCrop(crop.parcel_crop_id)" class="hover:text-rose-500 transition-colors p-1" :title="$t('dashboard.delete')">
                      <i class="bx bx-trash text-base"></i>
                    </button>
                  </div>
                </td>
              </tr>
              <tr v-if="!parcelCropsFromFullData.length">
                <td colspan="6" class="px-5 py-8 text-center text-gray-400 text-sm">
                  {{ $t('farmerParcelsShowId.noPlantingRecordedOnThisParcel') }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ===== MAP BANNER & SOIL DETAILS GRID ===== -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
      <!-- Left: Map (span 2) -->
      <!-- overflow-hidden retiré du wrapper : il coupait les tuiles pendant l'animation de zoom.
           Le clip est géré par .leaflet-container via les styles scoped ci-dessous. -->
      <div class="lg:col-span-2 relative h-[400px] rounded-2xl shadow-sm border border-gray-100">
        <!-- The Map -->
        <div id="map" class="w-full h-full z-0 bg-gray-200"></div>

        <!-- Overlay info parcelle (top-left) -->
        <div class="absolute top-4 left-4 z-10 bg-white/95 backdrop-blur-md p-4 rounded-[18px] shadow-lg border border-white/40 w-60">
          <h3 class="text-[11px] font-semibold text-gray-500 uppercase tracking-widest mb-3">{{ parcelData.name || 'Parcelle' }}</h3>
          <div class="flex justify-between items-start">
            <div>
              <p class="text-[11px] text-gray-400 mb-0.5">{{ $t('farmerParcelsShowId.area') }}</p>
              <p class="text-[14px] font-semibold text-gray-900">{{ formatM2(parcelAreaHa) !== '- m²' ? parcelAreaHa + ' ha' : '2.8 ha' }}</p>
            </div>
            <div>
              <p class="text-[11px] text-gray-400 mb-0.5">{{ $t('farmerParcelsShowId.created') }}</p>
              <p class="text-[14px] font-semibold text-gray-900">{{ parcelData.created_at ? formatDate(parcelData.created_at) : '—' }}</p>
            </div>
          </div>
        </div>

        <!-- Overlay sol (bottom-left) -->
        <div v-if="soilMetrics.length" class="absolute bottom-4 left-4 z-10 bg-white/95 backdrop-blur-md rounded-[18px] p-3.5 border border-white/40 shadow-lg w-[290px]">
          <!-- Mini-header -->
          <div class="flex items-center justify-between mb-2.5">
            <div class="flex items-center gap-1.5">
              <i class="bx bx-vial text-emerald-600 text-sm"></i>
              <span class="text-[9px] font-bold text-gray-500 uppercase tracking-widest">{{ $t('farmerParcelsShowId.soilComposition') }}</span>
            </div>
            <span :class="['text-[8px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider', soilGlobalBadge.cls]">
              {{ soilGlobalBadge.label }}
            </span>
          </div>
          <!-- Grille 2 colonnes -->
          <div class="grid grid-cols-2 gap-1.5">
            <div
              v-for="m in soilMetrics"
              :key="m.key"
              :class="['flex items-center gap-2 px-2.5 py-2 rounded-xl border', soilChipStyle(m.status)]"
            >
              <span :class="['w-1.5 h-1.5 rounded-full flex-shrink-0', soilDotColor(m.status)]"></span>
              <div class="min-w-0">
                <p class="text-[8.5px] font-semibold text-gray-500 uppercase tracking-wide leading-none mb-0.5 truncate">{{ m.label }}</p>
                <div class="flex items-baseline gap-0.5">
                  <span class="text-[12px] font-bold text-gray-900 leading-none">{{ m.value }}</span>
                  <span class="text-[8px] text-gray-400 font-medium ml-0.5">{{ m.unit }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Analyse & Diagnostic du sol -->
      <div class="lg:col-span-1 bg-white rounded-2xl p-7 shadow-sm border border-gray-100/50 flex flex-col justify-between h-[400px]">
        <div>
          <div class="flex justify-between items-center mb-6">
            <h3 class="text-[15px] font-medium text-gray-900">{{ $t('farmerParcelsShowId.soilAnalysisDiagnosis') }}</h3>
            <span class="w-8 h-8 bg-emerald-50 rounded-xl flex items-center justify-center text-emerald-600">
              <i class="bx bx-vial text-lg"></i>
            </span>
          </div>

          <div class="bg-gradient-to-br from-emerald-50/40 to-teal-50/10 p-5 rounded-2xl border border-emerald-100/30 flex flex-col justify-between min-h-[260px]">
            <div>
              <span class="inline-flex items-center gap-1.5 px-2.5 py-1 bg-emerald-50 text-emerald-800 text-[10px] font-bold uppercase rounded-md tracking-wider mb-4">
                <i class="bx bx-check-shield text-xs"></i> {{ $t('farmerParcelsShowId.agronomicDiagnosis') }}
              </span>
              <p class="text-[12px] leading-relaxed text-gray-700 italic">
                "{{ soilSynthesis }}"
              </p>
            </div>

            <div class="mt-6 flex items-center gap-2 pt-4 border-t border-emerald-100/20 text-[11px] text-gray-400 font-medium">
              <i class="bx bx-info-circle text-[14px] text-emerald-600"></i>
              <span>{{ $t('farmerParcelsShowId.generatedFromPhysicalAndChemicalSoilData') }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ===== TOP GRID: MÉTÉO & ALERTES ===== -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
      
      <!-- Météo & Prévisions (Col span 2) -->
      <div class="lg:col-span-2 bg-white rounded-2xl p-7 shadow-sm border border-gray-100/50 flex flex-col justify-between">
        <div>
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <h2 class="text-xl font-semibold">{{ $t('farmerParcelsShowId.weatherForecasts') }}</h2>
              <span v-if="isFree" class="text-[9px] font-bold text-amber-600 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-full uppercase tracking-wider">
                {{ $t('dashboard.weatherFreeBadge') }}
              </span>
            </div>
            <div class="flex items-center gap-1.5 px-3 py-1.5 bg-[#f8fafc] rounded-lg">
              <span :class="['w-1.5 h-1.5 rounded-full flex-shrink-0', weatherAge && weatherAge.includes('j') ? 'bg-amber-400' : 'bg-emerald-500']"></span>
              <span class="text-[11px] font-semibold text-gray-500">
                {{ weatherAge ? `Mis à jour ${weatherAge}` : 'Open-Meteo' }}
              </span>
            </div>
          </div>
          <p class="text-[12px] text-gray-400 mb-6">
            <span v-if="isFree">{{ $t('farmerParcelsShowId.t3DayForecast') }} <NuxtLink :to="localePath('/farmer/pricing-plans')" class="text-amber-600 font-semibold hover:underline">{{ $t('dashboard.upgradeToPro') }}</NuxtLink> {{ $t('farmerParcelsShowId.for15Days') }}</span>
            <span v-else>{{ $t('farmerParcelsShowId.t15DayForecastSourceOpenMeteoEcmwf') }}</span>
          </p>

          <template v-if="todayWeather">
            <div class="flex items-center justify-between mb-8">
              <div>
                <div class="flex items-end gap-2 mb-3">
                  <span class="text-4xl font-bold tracking-tight">{{ todayWeather.day ? Math.round(todayWeather.day.maxtemp_c) : '--' }}°C</span>
                  <span class="text-gray-500 text-[14px] mb-1">/ {{ todayWeather.day?.condition?.text || 'Ensoleillé' }}</span>
                </div>
                <div class="flex items-center gap-4 text-[12px] text-gray-500 font-medium">
                  <span class="flex items-center gap-1.5"><i class="bx bx-droplet text-gray-400"></i> {{ todayWeather.day?.avghumidity || '--' }}%</span>
                  <span class="flex items-center gap-1.5"><i class="bx bx-wind text-gray-400"></i> {{ todayWeather.day ? Math.round(todayWeather.day.maxwind_kph) : '--' }} km/h</span>
                </div>
              </div>
              <div class="w-20 h-20 bg-[#ecfdf5] rounded-[16px] flex items-center justify-center text-emerald-500 text-4xl shadow-inner border border-emerald-50/50">
                <span class="filter drop-shadow-sm">{{ getWeatherIcon(todayWeather.day?.condition?.text) }}</span>
              </div>
            </div>

            <div :class="['grid gap-2 mb-2', isFree ? 'grid-cols-3' : 'grid-cols-5']">
              <div v-for="(day, idx) in upcomingForecasts" :key="idx" class="flex flex-col items-center text-center">
                <span class="text-[10px] font-bold text-gray-400 uppercase mb-2">{{ new Date(day.date).toLocaleDateString('fr-FR', { weekday: 'short' }).replace('.', '') }}</span>
                <span class="text-emerald-500 text-xl mb-2">{{ getWeatherIcon(day.day?.condition?.text) }}</span>
                <span class="text-[13px] font-bold">{{ Math.round(day.day?.maxtemp_c) }}°</span>
                <span class="text-[11px] text-gray-400">{{ Math.round(day.day?.mintemp_c) }}°</span>
              </div>

              <!-- Slots verrouillés pour les jours PRO (FREE uniquement) -->
              <template v-if="isFree">
                <div v-for="n in 2" :key="`locked-${n}`" class="flex flex-col items-center text-center opacity-40">
                  <span class="text-[10px] font-bold text-gray-300 uppercase mb-2">J+{{ 3 + n }}</span>
                  <i class="bx bx-lock-alt text-gray-300 text-xl mb-2"></i>
                  <span class="text-[13px] font-bold text-gray-300">--°</span>
                  <span class="text-[11px] text-gray-200">--°</span>
                </div>
              </template>
            </div>

            <!-- CTA upgrade si FREE -->
            <div v-if="isFree" class="flex items-center gap-2 mt-3 px-3 py-2 bg-amber-50 border border-amber-100 rounded-xl">
              <i class="bx bx-crown text-amber-500 text-sm flex-shrink-0"></i>
              <p class="text-[11px] text-amber-700 flex-1">
                <NuxtLink :to="localePath('/farmer/pricing-plans')" class="font-bold hover:underline">{{ $t('farmerParcelsShowId.upgradeToPro') }}</NuxtLink>
                {{ $t('farmerParcelsShowId.toAccess15DayForecasts') }}
              </p>
            </div>
          </template>
          <template v-else>
            <div class="text-center py-10 text-sm text-gray-400">{{ $t('dashboard.weatherUnavailable') }}</div>
          </template>
        </div>
      </div>

      <!-- Alertes Actives (Col span 1) -->
      <div class="lg:col-span-1 bg-[#fcfcfc] rounded-[24px] p-7 border border-gray-100/50 flex flex-col h-full shadow-sm">
        <div class="flex justify-between items-center mb-6">
          <div>
            <h3 class="text-[15px] font-medium text-gray-900">{{ $t('dashboard.todayAlerts') }}</h3>
            <p class="text-[11px] text-gray-400 mt-0.5">{{ new Date().toLocaleDateString('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' }) }}</p>
          </div>
          <span v-if="todayAlerts.length" class="px-2.5 py-0.5 bg-rose-50 text-rose-600 rounded-full text-xs font-bold">
            {{ todayAlerts.length }}
          </span>
        </div>

        <!-- Aucune alerte aujourd'hui -->
        <div v-if="!todayAlerts.length" class="flex flex-col items-center justify-center flex-1 text-center py-8">
          <span class="w-12 h-12 bg-emerald-50 rounded-full flex items-center justify-center text-emerald-600 mb-4">
            <i class="bx bx-check-shield text-2xl"></i>
          </span>
          <h4 class="text-[14px] font-semibold text-gray-900 mb-1">{{ $t('dashboard.noAlertToday') }}</h4>
          <p class="text-[12px] text-gray-400 max-w-[180px] leading-relaxed">{{ $t('farmerParcelsShowId.favourableConditionsForThisParcelToday') }}</p>
        </div>

        <!-- Alertes du jour triées par sévérité -->
        <div v-else class="space-y-3 flex-1">
          <div
            v-for="alert in todayAlerts"
            :key="`${alert.type}-${alert.date}`"
            :class="['rounded-xl p-4 border-l-[3px] transition-all', getSeverityClass(alert.severity).bg]"
          >
            <div class="flex gap-3">
              <i :class="['bx text-xl mt-0.5 flex-shrink-0', getAlertIcon(alert.type)]"></i>
              <div class="min-w-0">
                <div class="flex items-center gap-2 mb-0.5">
                  <h4 class="text-[13px] font-semibold text-gray-900 truncate">{{ getAlertTitle(alert.type) }}</h4>
                  <span :class="['text-[8px] font-bold text-white px-1.5 py-0.5 rounded uppercase tracking-wider flex-shrink-0', getSeverityClass(alert.severity).badge]">
                    {{ alert.severity }}
                  </span>
                </div>
                <p class="text-[11.5px] text-gray-500 leading-snug line-clamp-2">{{ alert.message }}</p>
                <p v-if="alert.action" class="text-[11px] text-emerald-700 font-medium mt-1 flex items-center gap-1">
                  <i class="bx bx-bulb text-emerald-600 flex-shrink-0"></i>
                  <span class="truncate">{{ alert.action }}</span>
                </p>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-5 pt-4 border-t border-gray-100/50">
          <NuxtLink
            :to="localePath(`/farmer/parcels/alerts/${fieldIdParam}`)"
            class="text-[13px] text-gray-500 hover:text-[#013b28] transition-colors flex items-center justify-center gap-2 font-medium w-full"
          >
            {{ $t('dashboard.alertHistory') }} <i class="bx bx-right-arrow-alt text-lg"></i>
          </NuxtLink>
        </div>
      </div>
    </div>

    <!-- ===== GRAPHE TENDANCES ATMOSPHÉRIQUES ===== -->
    <div class="mb-6 bg-[#0f172a] rounded-2xl p-6 shadow-sm overflow-hidden">
      <!-- Header -->
      <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
        <div>
          <p class="text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-0.5">{{ $t('farmerParcelsShowId.atmosphericTrends') }}</p>
          <p class="text-[13px] font-semibold text-slate-200">
            {{ $t('farmerParcelsShowId.temperaturePrecipitation') }}
            <span class="text-slate-400 font-normal">{{ isFree ? '3 jours (offre Gratuite)' : `${upcomingForecasts.length} jours` }}</span>
          </p>
        </div>
        <!-- Légende -->
        <div class="flex items-center gap-5 flex-wrap">
          <div class="flex items-center gap-1.5">
            <span class="w-6 h-0.5 rounded-full bg-[#10b481] inline-block"></span>
            <span class="text-[10px] text-[#10b481] font-semibold">{{ $t('farmerParcelsShowId.tempMaxC') }}</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="w-6 h-0.5 rounded-full bg-sky-400 inline-block"></span>
            <span class="text-[10px] text-sky-400 font-semibold">{{ $t('farmerParcelsShowId.tempMinC') }}</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="w-3 h-3 rounded-sm bg-blue-500/40 border border-blue-400/60 inline-block"></span>
            <span class="text-[10px] text-blue-400 font-semibold">{{ $t('farmerParcelsShowId.precipitationMm') }}</span>
          </div>
        </div>
      </div>

      <!-- Canvas -->
      <div class="relative h-64">
        <canvas id="weatherTrendChart"></canvas>
      </div>

      <!-- CTA upgrade FREE -->
      <div v-if="isFree" class="mt-4 flex items-center gap-2.5 px-4 py-3 bg-amber-500/10 border border-amber-500/20 rounded-xl">
        <i class="bx bx-crown text-amber-400 text-base flex-shrink-0"></i>
        <p class="text-[11px] text-amber-300 leading-relaxed">
          <NuxtLink :to="localePath('/farmer/pricing-plans')" class="font-bold text-amber-400 hover:underline">{{ $t('farmerParcelsShowId.upgradeToPro') }}</NuxtLink>
          {{ $t('farmerParcelsShowId.toView15DayTrendsAndAccessHourlyForecast') }}
        </p>
      </div>
    </div>
  </div>

  <!-- Modal Confirmation Suppression Plantation -->
  <Teleport to="body">
    <transition name="pop-notification">
      <div v-if="showDeleteCropModal" class="fixed inset-0 flex items-center justify-center z-[100] px-4">
        <div class="absolute inset-0 bg-[#022c22]/80 backdrop-blur-sm" @click="showDeleteCropModal = false"></div>
        <div class="bg-white rounded-3xl p-10 w-full max-w-sm text-center shadow-2xl relative z-10">
          <div class="w-20 h-20 bg-rose-50 rounded-2xl flex items-center justify-center mx-auto mb-6">
            <i class="bx bx-trash text-4xl text-rose-500"></i>
          </div>
          <h3 class="text-xl font-bold text-[#022c22] mb-3">{{ $t('farmerParcelsShowId.deleteThePlanting') }}</h3>
          <p class="text-gray-500 text-[13px] mb-8">{{ $t('farmerParcelsShowId.thisActionCannotBeUndoneAllDataLinkedToT') }}</p>
          <div class="flex flex-col gap-3">
            <button @click="deleteCropConfirmed" class="w-full py-3.5 bg-rose-500 text-white rounded-xl font-bold text-[12px] uppercase tracking-wider hover:bg-rose-600 transition-all">
              {{ $t('dashboard.deletePermanently') }}
            </button>
            <button @click="showDeleteCropModal = false" class="w-full py-3.5 bg-gray-50 text-gray-500 rounded-xl font-bold text-[12px] uppercase tracking-wider hover:bg-gray-100 transition-all">
              {{ $t('dashboard.cancel') }}
            </button>
          </div>
        </div>
      </div>
    </transition>
  </Teleport>
</template>

<script setup lang="ts">
const { t: tr } = useI18n()
definePageMeta({ layout: "dashboard" })

import { reactive, ref, computed, onMounted, onUnmounted, watch, nextTick } from "vue"
import { useRoute, useRouter } from "vue-router"
import { useAuthStore } from "~/stores/auth"
import { useApi } from "~/composables/useApi"
import { usePlan } from "~/composables/usePlan"
import Chart from "chart.js/auto"
const localePath = useLocalePath()

const router = useRouter()
const authStore = useAuthStore()
const { apiFetch } = useApi()
const { isFree } = usePlan()

const { t: nuxtT, locale } = useI18n();
const t = (key: string) => nuxtT(`dashboard.${key}`);
const currentLocale = computed(() => locale.value)

const route = useRoute()
const fieldIdParam = route.params.id as string ?? null

// ===== MÉTÉO ======
// Plan FREE : 3 jours affichés | Plan PRO : jusqu'à 15 jours stockés, 5 affichés
const forecastDisplayLimit = computed(() => isFree.value ? 3 : 5)

const upcomingForecasts = computed(() => {
  if (!forecastDays.value) return [];
  const todayStr = new Date().toISOString().split('T')[0] ?? "";
  return forecastDays.value.filter((d: any) => d.date >= todayStr).slice(0, forecastDisplayLimit.value);
});

const todayWeather = computed(() => {
  return upcomingForecasts.value.length > 0 ? upcomingForecasts.value[0] : null;
});

// ===== ÉTAT =====
const currentWeather = ref<any>(null)
const forecastDays = ref<any[]>([])
const parcelPoints = ref<any[]>([])
const alerts = ref<any[]>([])
const translatedAlerts = ref<any[]>([])
const weatherAnalysis = ref<any>(null)
const weatherSummary = ref<any>(null)
const weatherFetchedAt = ref<string | null>(null)
const metadata = ref<any>({})
const selectedTab = ref("points")
const translatedCurrentCondition = ref("")
const currentTime = ref("")
const parcelFullData = reactive<any>({})
const parcelData = reactive<any>({})
const ownerData = reactive<any>({})
const soilQualities = reactive<any[]>([])
// ✅ FIX: tasks vient de fullData.tasks.tasks (tableau à la racine)
const tasks = ref<any[]>([])
const harvestHistory = ref<any[]>([])
const analyticsData = ref<any[]>([])
const selectedParcel = ref<any>(null)
const parcelCrops = ref<any[]>([])

const showDeleteCropModal = ref(false)
const cropToDeleteId = ref<number | null>(null)
const paginatedHarvest = ref<any[]>([])
const itemsPerPage = 5
const currentPage = ref(1)

const colorMap: Record<string, string> = {
  nitrogen: "#10b481",
  soc:      "#c99383",
  clay:     "#6d4c41",
  phh2o:    "#5fd4a2",
  sand:     "#f4a261",
  silt:     "#219ebc",
}

// ===== HORLOGE =====
let intervalId: ReturnType<typeof setInterval>

onMounted(() => {
  updateTime()
  intervalId = setInterval(updateTime, 1000)
})

onUnmounted(() => {
  clearInterval(intervalId)
  weatherTrendChart?.destroy()
  taskChart?.destroy()
  yieldChart?.destroy()
})

// ===== MAP INITIALIZATION =====
let L: any;
let map: any;

async function initMap() {
  if (!import.meta.client || map) return;
  
  L = await import("leaflet");
  await import("leaflet/dist/leaflet.css");
  
  const commonOpts = {
    tileSize: 256,
    keepBuffer: 4,
    updateWhenIdle: false,
    updateWhenZooming: false,
  }
  // maxNativeZoom : niveau max où ESRI a réellement des tuiles pour Madagascar.
  // Au-delà, Leaflet upscale le dernier niveau disponible (pixelisé mais sans "Map data not yet available").
  const satellite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    { attribution: "Esri", maxZoom: 19, maxNativeZoom: 17, ...commonOpts },
  )
  const streets = L.tileLayer(
    "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    { attribution: "OSM", maxZoom: 19, maxNativeZoom: 19, ...commonOpts },
  )

  map = L.map("map", {
    center: [-18.8792, 47.5079],
    zoom: 6,
    maxZoom: 19,
    layers: [satellite],
    zoomControl: false,
    zoomSnap: 1,
    zoomDelta: 1,
  })

  L.control.layers({ Satellite: satellite, "Street Map": streets }, {}, { position: 'topright' }).addTo(map)

  // Recalcule les dimensions du conteneur après rendu pour éviter les tuiles grises
  map.whenReady(() => setTimeout(() => map.invalidateSize(false), 150))

  if (parcelPoints.value.length >= 3) {
    const latlngs = parcelPoints.value.map(p => [p.lat, p.lng]);
    const poly = L.polygon(latlngs, {
      color: "#10b481",
      fillColor: "#10b481",
      fillOpacity: 0.2,
      weight: 3
    }).addTo(map);
    map.fitBounds(poly.getBounds(), { padding: [40, 40] });
  } else if (parcelPoints.value.length > 0) {
    map.setView([parcelPoints.value[0].lat, parcelPoints.value[0].lng], 15);
  }

  // Ajouter les alertes feu sur la carte (seulement si le foyer est détecté aujourd'hui)
  const todayDate = new Date().toISOString().split('T')[0]
  alerts.value.forEach((alert: any) => {
    if (alert.type?.includes("FEU") && alert.latitude && alert.longitude && alert.date === todayDate) {
      // Icône de feu personnalisée
      const fireIcon = L.divIcon({
        className: 'bg-transparent',
        html: `<div class="w-8 h-8 bg-red-500 rounded-full flex items-center justify-center text-white shadow-[0_0_15px_rgba(239,68,68,0.8)] border-2 border-white animate-pulse"><i class='bx bxs-flame'></i></div>`,
        iconSize: [32, 32],
        iconAnchor: [16, 16]
      });
      
      // Ajouter le marqueur du feu
      L.marker([alert.latitude, alert.longitude], { icon: fireIcon })
        .addTo(map)
        .bindPopup(`<div class="text-center"><b class="text-red-600">🔥 Foyer d'Incendie</b><br><span class="text-xs">Distance: ${alert.distance_km} km</span></div>`);
      
      // Ajouter un cercle de danger (rayon d'alerte)
      L.circle([alert.latitude, alert.longitude], {
        color: 'red',
        fillColor: '#f03',
        fillOpacity: 0.05,
        radius: 5000 // 5km radius visuel
      }).addTo(map);
    }
  });
}

function updateTime() {
  const now = new Date()
  currentTime.value = `${now.getHours().toString().padStart(2, "0")}:${now.getMinutes().toString().padStart(2, "0")}`
}

// ===== MÉTÉO =====
// ✅ FIX: mapping complet depuis la vraie structure API
function updateWeatherForecast(data: any) {
  const weatherData = data?.weather_data?.data
  if (!weatherData) {
    currentWeather.value = null
    forecastDays.value = []
    parcelPoints.value = []
    alerts.value = []
    metadata.value = {}
    return
  }

  // ✅ current est directement weatherData.current (temp_c, wind_kph, humidity, uv, condition.text)
  currentWeather.value = weatherData.current ?? null

  // ✅ forecastday est dans weatherData.forecast.forecastday (pas daily_forecast)
  forecastDays.value = weatherData.forecast?.forecastday ?? []

  parcelPoints.value = data?.parcel?.points ?? []

  alerts.value = data?.weather_data?.alerts ?? []

  const meta = data?.weather_data?.metadata
  metadata.value = meta ? {
    location:        meta.location_name,
    forecast_period: `${meta.start} → ${meta.end}`,
    risk_level:      meta.risk_level,
  } : {}

  // Ajout de l'analyse et du résumé
  weatherAnalysis.value = data?.weather_data?.analysis ?? null
  weatherSummary.value = data?.weather_data?.summary ?? null
  // Horodatage du dernier fetch
  weatherFetchedAt.value = data?.weather_data?.fetched_at ?? null
}

// Âge des données météo (ex: "il y a 45 min", "il y a 2h")
const weatherAge = computed(() => {
  if (!weatherFetchedAt.value) return null
  const fetched = new Date(weatherFetchedAt.value)
  const diffMs  = Date.now() - fetched.getTime()
  const diffMin = Math.floor(diffMs / 60000)
  if (diffMin < 1)  return tr('farmerParcelsShowId.justNow')
  if (diffMin < 60) return `il y a ${diffMin} min`
  const diffH = Math.floor(diffMin / 60)
  if (diffH < 24)   return `il y a ${diffH}h`
  return `il y a ${Math.floor(diffH / 24)}j`
})

// ✅ FIX: todayForecast cherche dans forecastday[] qui sont des objets { date, day, hour, astro }
const todayForecast = computed(() => {
  if (!forecastDays.value.length) return null
  const today = new Date().toISOString().split("T")[0]
  return forecastDays.value.find((d: any) => d.date === today) ?? forecastDays.value[0] ?? null
})

function getAlertTitle(type: string) {
  const map: Record<string, string> = {
    'DROUGHT_RISK': 'waterStress',
    'HEAVY_RAIN':   'heavyRain',
    'FROST_RISK':   'frostRisk',
    'STRONG_WIND':  'strongWind',
    'HIGH_HUMIDITY': 'highHumidity',
  }
  const cleanType = type.replace(/^[\u2300-\u27BF\uD83C-\uDBFF\uDC00-\uDFFF\u2000-\u32FF⏰🔔🧪🌱🔥🌧️❄️💨💧🌵]+\s*/, "")
  return map[type] ? t(map[type]) : (cleanType || type)
}

function getAlertIcon(type: string) {
  const t = type.toLowerCase()
  if (t.includes('feu') || t.includes('fire')) return 'bxs-flame text-red-500 animate-pulse'
  if (t.includes('pluie') || t.includes('rain')) return 'bx-cloud-rain text-blue-500'
  if (t.includes('gel') || t.includes('frost')) return 'bx-snowflake text-sky-400'
  if (t.includes('vent') || t.includes('wind')) return 'bx-wind text-blue-400'
  if (t.includes('humidité') || t.includes('humidity')) return 'bx-water text-teal-400'
  if (t.includes('sécheresse') || t.includes('drought') || t.includes('stress')) return 'bx-sun text-amber-600'
  if (t.includes('tâche') || t.includes('task')) return 'bx-time-five text-amber-500'
  if (t.includes('ph') || t.includes('acide')) return 'bx-vial text-emerald-500'
  if (t.includes('azote') || t.includes('nitrogen')) return 'bx-leaf text-emerald-600'
  return 'bx-error-circle text-gray-400'
}

function getSeverityClass(severity: string) {
  const s = severity?.toUpperCase() || 'LOW'
  if (s === 'CRITICAL' || s === 'CRITIQUE') {
    return {
      bg: 'bg-red-50/40 border-red-600',
      badge: 'bg-red-600 text-white',
      text: 'text-red-800'
    }
  } else if (s === 'HIGH' || s === 'ÉLEVÉE' || s === 'ÉLEVÉ') {
    return {
      bg: 'bg-orange-50/40 border-orange-400',
      badge: 'bg-orange-400 text-white',
      text: 'text-orange-800'
    }
  } else if (s === 'MEDIUM' || s === 'MOYEN') {
    return {
      bg: 'bg-amber-50/40 border-amber-400',
      badge: 'bg-amber-400 text-white',
      text: 'text-amber-800'
    }
  } else {
    return {
      bg: 'bg-blue-50/40 border-blue-500',
      badge: 'bg-blue-500 text-white',
      text: 'text-blue-800'
    }
  }
}

function getDayName(dateStr: string) {
  return new Date(dateStr).toLocaleDateString(currentLocale.value, { weekday: "long" })
}

function getDayNameShort(dateStr: string) {
  return new Date(dateStr).toLocaleDateString(currentLocale.value, { weekday: "short" })
}

// Dictionnaire complet des 65 conditions officielles WeatherAPI en français
const weatherIconMap: Record<string, string> = {
  // ☀️ Soleil / Ciel clair
  "Ensoleillé":                               "☀️",
  "Clair":                                    "🌙",

  // ⛅ Partiellement nuageux
  "Partiellement nuageux":                    "⛅",

  // ☁️ Nuageux / Couvert
  "Nuageux":                                  "☁️",
  "Couvert":                                  "☁️",

  // 🌫️ Brume / Brouillard
  "Brume":                                    "🌫️",
  "Brouillard":                               "🌫️",
  "Brouillard givrant":                       "🌫️",

  // 🌦️ Pluie légère / Bruine
  "Pluie éparse à proximité":                 "🌦️",
  "Bruine légère éparse":                     "🌦️",
  "Bruine légère":                            "🌦️",
  "Pluie légère éparse":                      "🌦️",
  "Pluie légère":                             "🌦️",
  "Averses légères":                          "🌦️",

  // 🌧️ Pluie modérée à forte
  "Pluie modérée par moments":                "🌧️",
  "Pluie modérée":                            "🌧️",
  "Pluie forte par moments":                  "🌧️",
  "Pluie forte":                              "🌧️",
  "Averses modérées ou fortes":               "🌧️",
  "Averses torrentielles":                    "🌧️",

  // ❄️ Neige / Verglas / Grésil
  "Neige éparse à proximité":                 "❄️",
  "Grésil épars à proximité":                 "🌨️",
  "Bruine verglaçante éparse à proximité":    "❄️",
  "Rafales de neige":                         "🌨️",
  "Blizzard":                                 "🌨️",
  "Bruine verglaçante":                       "❄️",
  "Forte bruine verglaçante":                 "❄️",
  "Pluie verglaçante légère":                 "❄️",
  "Pluie verglaçante modérée à forte":        "❄️",
  "Léger grésil":                             "🌨️",
  "Grésil modéré à fort":                     "🌨️",
  "Neige légère éparse":                      "❄️",
  "Neige légère":                             "❄️",
  "Neige modérée éparse":                     "❄️",
  "Neige modérée":                            "❄️",
  "Neige forte éparse":                       "❄️",
  "Neige forte":                              "❄️",
  "Averses de grésil léger":                  "🌨️",
  "Averses de grésil modéré ou fort":         "🌨️",
  "Averses de neige légère":                  "❄️",
  "Averses de neige modérée ou forte":        "❄️",

  // ⛈️ Orages / Grêle
  "Foyers orageux à proximité":               "⛈️",
  "Grêle":                                    "⛈️",
  "Averses de grêle légère":                  "⛈️",
  "Averses de grêle modérée ou forte":        "⛈️",
  "Pluie légère éparse avec orages":          "⛈️",
  "Pluie modérée ou forte avec orages":       "⛈️",
  "Neige légère éparse avec orages":          "⛈️",
  "Neige modérée ou forte avec orages":       "⛈️",
}

function getWeatherIcon(condition?: string): string {
  if (!condition) return "🌡️"

  // 1. Correspondance exacte (conditions officielles WeatherAPI FR)
  if (weatherIconMap[condition]) return weatherIconMap[condition]

  // 2. Fallback par mots-clés pour variantes non officielles (ex: "Orage", "Orage avec grêle légère")
  const c = condition.toLowerCase()
  if (c.includes("orage") || c.includes("grêle") || c.includes("tempête")) return "⛈️"
  if (c.includes("neige") || c.includes("grésil") || c.includes("blizzard"))  return "❄️"
  if (c.includes("averse") || c.includes("bruine"))                            return "🌦️"
  if (c.includes("pluie forte") || c.includes("forte pluie"))                 return "🌧️"
  if (c.includes("pluie"))                                                     return "🌧️"
  if (c.includes("brouillard") || c.includes("brume"))                        return "🌫️"
  if (c.includes("partiellement") || c.includes("partly"))                    return "⛅"
  if (c.includes("couvert") || c.includes("nuageux") || c.includes("cloudy")) return "☁️"
  if (c.includes("clair") || c.includes("clear"))                             return "🌙"
  if (c.includes("ensoleillé") || c.includes("sunny") || c.includes("sun"))  return "☀️"

  return "🌡️"
}

// ===== TRADUCTIONS =====
const translationCache = useState("translationCache", () => ({} as Record<string, string>))

const removeEmojis = (text: string) =>
  text.replace(/([\u2700-\u27BF]|[\uE000-\uF8FF]|[\uD83C-\uDBFF\uDC00-\uDFFF])/g, "")

async function translateText(text: string, sourceLang = "fr") {
  const targetLang = currentLocale.value || "en"
  if (sourceLang === targetLang) return { translated: text, original: text }
  if (translationCache.value[text]) return { translated: translationCache.value[text], original: text }

  try {
    const url = `https://api.mymemory.translated.net/get?q=${encodeURIComponent(text)}&langpair=${sourceLang}|${targetLang}`
    const res = await fetch(url)
    const json = await res.json()
    const translatedText = json?.responseData?.translatedText || text
    translationCache.value[text] = translatedText
    return { translated: translatedText, original: text }
  } catch {
    translationCache.value[text] = text
    return { translated: text, original: text }
  }
}

async function translateAlerts(alertList: any[]) {
  if (!alertList || !alertList.length) {
    translatedAlerts.value = []
    return
  }
  translatedAlerts.value = await Promise.all(
    alertList.map(async (alert) => {
      const messageRes = await translateText(removeEmojis(alert.message))
      const actionRes  = await translateText(removeEmojis(alert.action))
      return {
        ...alert,
        message:         messageRes.translated,
        messageOriginal: messageRes.original,
        action:          actionRes.translated,
        actionOriginal:  actionRes.original,
      }
    })
  )
}

async function translateCurrentWeatherCondition() {
  // ✅ FIX: condition est un objet { text, code, icon } dans l'API WeatherAPI
  const conditionText = currentWeather.value?.condition?.text
  if (conditionText) {
    const res = await translateText(removeEmojis(conditionText))
    translatedCurrentCondition.value = res.translated
    currentWeather.value.conditionOriginal = res.original
  } else {
    translatedCurrentCondition.value = ""
  }
}

// Alertes du jour uniquement (date === aujourd'hui), triées par sévérité
const todayStr = new Date().toISOString().split("T")[0] ?? ""
const SEV_ORDER: Record<string, number> = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 }
const todayAlerts = computed(() =>
  [...translatedAlerts.value]
    .filter(a => (a.date ?? "").startsWith(todayStr))
    .sort((a, b) => (SEV_ORDER[a.severity] ?? 4) - (SEV_ORDER[b.severity] ?? 4))
)

watch(alerts, (val) => { translateAlerts(val) }, { immediate: true })
watch(currentWeather, () => { translateCurrentWeatherCondition() })

// ===== SOL =====
function updateSoilQualities(layers: any[]) {
  if (!layers || !Array.isArray(layers)) return
  soilQualities.length = 0
  layers.forEach((layer) => {
    soilQualities.push({
      name:  layer.name,
      value: layer.depths?.[0]?.values?.mean ?? null,
      unit:  layer.unit_measure?.mapped_units ?? "",
    })
  })
}

const soilSynthesis = computed(() => {
  if (!soilQualities.length) {
    return tr('farmerParcelsShowId.insufficientSoilDataToProduceAnAgronomic')
  }

  const getVal = (name: string) => {
    const q = soilQualities.find(item => item.name.toLowerCase() === name.toLowerCase())
    return q && q.value !== null ? Number(q.value) : null
  }

  const ph = getVal("phh2o")
  const nitrogen = getVal("nitrogen")
  const clay = getVal("clay")
  const sand = getVal("sand")
  const soc = getVal("soc")

  let phDesc = ""
  if (ph !== null) {
    const realPh = ph > 15 ? ph / 10 : ph
    if (realPh < 6.0) {
      phDesc = "Le sol est acide, ce qui peut limiter l'assimilation de certains nutriments."
    } else if (realPh > 7.5) {
      phDesc = "Le sol est calcaire, bloquant potentiellement le phosphore."
    } else {
      phDesc = "Le pH du sol est optimal et neutre, idéal pour la plupart des cultures."
    }
  }

  let fertilityDesc = ""
  if (nitrogen !== null && soc !== null) {
    if (nitrogen < 30 || soc < 20) {
      fertilityDesc = "Un apport organique (compost ou engrais vert) est vivement recommandé pour stimuler la fertilité."
    } else {
      fertilityDesc = "Les niveaux de fertilité et de carbone organique sont bien équilibrés."
    }
  }

  let textureDesc = ""
  if (clay !== null && sand !== null) {
    if (clay > 35) {
      textureDesc = tr('farmerParcelsShowId.theClayTextureRetainsWaterWellWatchTheDr')
    } else if (sand > 50) {
      textureDesc = tr('farmerParcelsShowId.theSandyTextureDrainsQuicklyIrrigateOfte')
    } else {
      textureDesc = tr('farmerParcelsShowId.theSoilStructureIsBalancedAndFavourableT')
    }
  }

  const parts = [phDesc, textureDesc, fertilityDesc].filter(Boolean)
  if (parts.length > 0) {
    return parts.join(" ")
  }

  return tr('farmerParcelsShowId.soilGenerallyHealthyAndSuitableForStanda')
})

// ===== MÉTRIQUES SOL =====
const soilMetricDefs = [
  {
    key: 'phh2o',
    label: tr('farmerParcelsShowId.soilPh'),
    icon: 'bx-water',
    format: (v: number) => {
      const real = v > 15 ? +(v / 10).toFixed(1) : +v.toFixed(1)
      return { display: real.toFixed(1), unit: '' }
    },
    status: (v: number): 'optimal' | 'warning' | 'critical' => {
      const real = v > 15 ? v / 10 : v
      if (real < 5.5 || real > 8.5) return 'critical'
      if (real < 6.0 || real > 7.5) return 'warning'
      return 'optimal'
    },
    barWidth: (v: number) => {
      const real = v > 15 ? v / 10 : v
      return `${Math.min(100, (real / 14) * 100).toFixed(0)}%`
    },
  },
  {
    key: 'nitrogen',
    label: tr('farmerParcelsShowId.nitrogenN'),
    icon: 'bx-leaf',
    format: (v: number) => ({ display: v.toFixed(0), unit: 'cg/kg' }),
    status: (v: number): 'optimal' | 'warning' | 'critical' =>
      v < 30 ? 'critical' : v < 100 ? 'warning' : 'optimal',
    barWidth: (v: number) => `${Math.min(100, (v / 500) * 100).toFixed(0)}%`,
  },
  {
    key: 'clay',
    label: tr('farmerParcelsShowId.clay'),
    icon: 'bx-droplet',
    format: (v: number) => ({ display: (v / 10).toFixed(0), unit: '%' }),
    status: (v: number): 'optimal' | 'warning' | 'critical' =>
      v > 500 ? 'critical' : v > 350 ? 'warning' : 'optimal',
    barWidth: (v: number) => `${Math.min(100, (v / 1000) * 100).toFixed(0)}%`,
  },
  {
    key: 'sand',
    label: tr('farmerParcelsShowId.sand'),
    icon: 'bxs-circle',
    format: (v: number) => ({ display: (v / 10).toFixed(0), unit: '%' }),
    status: (v: number): 'optimal' | 'warning' | 'critical' =>
      v > 650 ? 'warning' : 'optimal',
    barWidth: (v: number) => `${Math.min(100, (v / 1000) * 100).toFixed(0)}%`,
  },
  {
    key: 'soc',
    label: tr('farmerParcelsShowId.organicCarbon'),
    icon: 'bx-atom',
    format: (v: number) => ({ display: (v / 10).toFixed(1), unit: 'g/kg' }),
    status: (v: number): 'optimal' | 'warning' | 'critical' =>
      v < 10 ? 'critical' : v < 20 ? 'warning' : 'optimal',
    barWidth: (v: number) => `${Math.min(100, (v / 120) * 100).toFixed(0)}%`,
  },
  {
    key: 'silt',
    label: tr('farmerParcelsShowId.silt'),
    icon: 'bx-landscape',
    format: (v: number) => ({ display: (v / 10).toFixed(0), unit: '%' }),
    status: (_v: number): 'optimal' | 'warning' | 'critical' => 'optimal',
    barWidth: (v: number) => `${Math.min(100, (v / 1000) * 100).toFixed(0)}%`,
  },
]

const soilMetrics = computed(() => {
  return soilMetricDefs
    .map((d) => {
      const q = soilQualities.find((item: any) => item.name?.toLowerCase() === d.key)
      if (!q || q.value === null || q.value === undefined) return null
      const raw = Number(q.value)
      const fmt = d.format(raw)
      return {
        key:      d.key,
        label:    d.label,
        icon:     d.icon,
        value:    fmt.display,
        unit:     fmt.unit,
        status:   d.status(raw),
        barWidth: d.barWidth(raw),
      }
    })
    .filter(Boolean) as Array<{
      key: string; label: string; icon: string
      value: string; unit: string
      status: 'optimal' | 'warning' | 'critical'
      barWidth: string
    }>
})

// Badge de santé global du sol (basé sur la pire métrique)
const soilGlobalBadge = computed(() => {
  const statuses = soilMetrics.value.map((m) => m.status)
  if (statuses.includes('critical')) return { cls: 'bg-rose-50 text-rose-600', label: tr('farmerParcelsShowId.criticalSoil') }
  if (statuses.includes('warning'))  return { cls: 'bg-amber-50 text-amber-600', label: tr('farmerParcelsShowId.averageSoil') }
  if (statuses.length)               return { cls: 'bg-emerald-50 text-emerald-600', label: tr('farmerParcelsShowId.healthySoil') }
  return { cls: 'bg-gray-50 text-gray-400', label: tr('common.unknown') }
})

function soilChipStyle(status: string) {
  if (status === 'optimal')  return 'bg-emerald-50/80 border-emerald-100/60'
  if (status === 'warning')  return 'bg-amber-50/80 border-amber-100/60'
  if (status === 'critical') return 'bg-rose-50/80 border-rose-100/60'
  return 'bg-white/60 border-gray-100'
}
function soilDotColor(status: string) {
  if (status === 'optimal')  return 'bg-emerald-500'
  if (status === 'warning')  return 'bg-amber-400'
  if (status === 'critical') return 'bg-rose-500'
  return 'bg-gray-300'
}

// ===== TÂCHES =====
// ✅ FIX: tasks viennent de fullData.tasks.tasks (pas parcel_crops[].tasks)
function updateTasks(fullData: any) {
  tasks.value = fullData.tasks?.tasks ?? []
}

const formatDate = (date: string) => {
  if (!date) return ""
  try {
    return new Date(date).toLocaleDateString(currentLocale.value === "fr" ? "fr-FR" : "en-GB", { day: "2-digit", month: "short", year: "numeric" })
  } catch {
    return date
  }
}

const nearestTasks = computed(() =>
  [...tasks.value]
    .filter((t) => t.status !== "Cancelled" && t.status !== "Done")
    .sort((a, b) => new Date(a.due_date).getTime() - new Date(b.due_date).getTime())
    .slice(0, 3)
)

// ===== CULTURES depuis fullData =====
// Filtre côté client pour ne garder QUE les cultures de CETTE parcelle
const parcelCropsFromFullData = computed(() => {
  const all = Array.isArray(parcelFullData.parcel_crops) ? parcelFullData.parcel_crops : []
  return all.filter((crop: any) => !crop.parcel || crop.parcel === fieldIdParam)
})

// ===== GRAPHIQUES =====
let taskChart: Chart | null = null
let yieldChart: Chart | null = null
let weatherTrendChart: Chart | null = null

function updateWeatherTrendChart() {
  const forecasts = upcomingForecasts.value
  if (!forecasts.length) return
  const ctx = document.getElementById('weatherTrendChart') as HTMLCanvasElement
  if (!ctx) return
  if (weatherTrendChart) weatherTrendChart.destroy()

  const labels  = forecasts.map((d: any) =>
    new Date(d.date).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric', month: 'short' })
  )
  const tempMax = forecasts.map((d: any) => d.day?.maxtemp_c ?? 0)
  const tempMin = forecasts.map((d: any) => d.day?.mintemp_c ?? 0)
  const precip  = forecasts.map((d: any) => d.day?.totalprecip_mm ?? 0)

  weatherTrendChart = new Chart(ctx.getContext('2d')!, {
    data: {
      labels,
      datasets: [
        {
          type: 'line' as const,
          label: tr('farmerParcelsShowId.maxTemperatureC'),
          data: tempMax,
          borderColor: '#10b481',
          backgroundColor: 'rgba(16,180,129,0.08)',
          borderWidth: 2.5,
          pointBackgroundColor: '#10b481',
          pointBorderColor: '#0f172a',
          pointBorderWidth: 2,
          pointRadius: 5,
          tension: 0.4,
          fill: false,
          yAxisID: 'yTemp',
          order: 1,
        },
        {
          type: 'line' as const,
          label: tr('farmerParcelsShowId.minTemperatureC'),
          data: tempMin,
          borderColor: '#38bdf8',
          backgroundColor: 'rgba(56,189,248,0.08)',
          borderWidth: 2.5,
          pointBackgroundColor: '#38bdf8',
          pointBorderColor: '#0f172a',
          pointBorderWidth: 2,
          pointRadius: 5,
          tension: 0.4,
          fill: false,
          yAxisID: 'yTemp',
          order: 2,
        },
        {
          type: 'bar' as const,
          label: tr('farmerParcelsShowId.precipitationMm'),
          data: precip,
          backgroundColor: 'rgba(56,189,248,0.30)',
          borderColor: 'rgba(56,189,248,0.65)',
          borderWidth: 1,
          borderRadius: 6,
          yAxisID: 'yPrecip',
          order: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#1e293b',
          titleColor: '#e2e8f0',
          bodyColor: '#94a3b8',
          borderColor: '#334155',
          borderWidth: 1,
          padding: 12,
          cornerRadius: 10,
          callbacks: {
            label: (ctx: any) => {
              if (ctx.dataset.label?.includes('Précip')) return ` ${ctx.parsed.y} mm`
              return ` ${ctx.parsed.y}°C`
            },
          },
        },
      },
      scales: {
        x: {
          grid: { color: 'rgba(255,255,255,0.04)' },
          border: { color: 'rgba(255,255,255,0.06)' },
          ticks: { color: '#64748b', font: { size: 10, weight: 'bold' as const } },
        },
        yTemp: {
          type: 'linear',
          position: 'left',
          grid: { color: 'rgba(255,255,255,0.04)' },
          border: { color: 'rgba(255,255,255,0.06)' },
          ticks: { color: '#10b481', font: { size: 10 }, callback: (v: any) => `${v}°` },
        },
        yPrecip: {
          type: 'linear',
          position: 'right',
          grid: { drawOnChartArea: false },
          border: { color: 'rgba(255,255,255,0.06)' },
          ticks: { color: '#38bdf8', font: { size: 10 }, callback: (v: any) => `${v}mm` },
          min: 0,
        },
      },
    },
  })
}

watch(upcomingForecasts, async () => {
  await nextTick()
  updateWeatherTrendChart()
})

function updateTaskChart() {
  // ✅ FIX: utilise tasks.value directement
  const statusCount = tasks.value.reduce((acc: Record<string, number>, t) => {
    acc[t.status] = (acc[t.status] || 0) + 1
    return acc
  }, {})

  const ctx = document.getElementById("taskPerformanceChart") as HTMLCanvasElement
  if (!ctx) return
  if (taskChart) taskChart.destroy()

  taskChart = new Chart(ctx.getContext("2d")!, {
    type: "doughnut",
    data: {
      labels: Object.keys(statusCount).map((s) => t(`status${s.replace(/\s+/g, "")}`)),
      datasets: [{
        label: t("chartTasksByStatus"),
        data: Object.values(statusCount),
        backgroundColor: ["#10b481", "#112830", "#f43f5e", "#fbbf24"],
        borderWidth: 0,
        hoverOffset: 10
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "80%",
      plugins: { 
        legend: { display: false } 
      },
    },
  })
}

function updateYieldEvolutionChart() {
  // ✅ FIX: yield_records à la racine de fullData, champ "yield" (pas r.yield → r.yield)
  const records = parcelFullData.yield_records ?? []
  if (!records.length) return

  const grouped: Record<string, number> = {}
  records.forEach((r: any) => {
    const monthYear = new Date(r.date).toLocaleString("default", { month: "short", year: "numeric" })
    grouped[monthYear] = (grouped[monthYear] || 0) + (r.yield ?? 0)
  })

  const labels = Object.keys(grouped).sort((a, b) => new Date(a).getTime() - new Date(b).getTime())
  const data   = labels.map((l) => grouped[l] ?? 0)

  const ctx = document.getElementById("yieldEvolutionChart") as HTMLCanvasElement
  if (!ctx) return
  if (yieldChart) yieldChart.destroy()

  yieldChart = new Chart(ctx.getContext("2d")!, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: t("chartYieldEvolution"),
        data,
        backgroundColor: "#10b481",
        borderRadius: 12,
        borderSkipped: false,
        barThickness: 24,
        hoverBackgroundColor: "#ffffff",
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: "#ffffff",
          titleColor: "#112830",
          bodyColor: "#112830",
          titleFont: { weight: 'bold' },
          padding: 12,
          cornerRadius: 12,
          displayColors: false
        },
      },
      scales: {
        x: { 
          grid: { display: false }, 
          ticks: { color: "rgba(255,255,255,0.4)", font: { size: 10, weight: "bold" } } 
        },
        y: { 
          beginAtZero: true, 
          grid: { color: "rgba(255,255,255,0.05)" },
          ticks: { color: "rgba(255,255,255,0.4)", font: { size: 10, weight: "bold" } } 
        },
      },
    },
  })
}

// ===== HARVEST =====
function calculateTrends() {
  if (!harvestHistory.value.length) return

  const grouped = harvestHistory.value.reduce((acc: Record<string, any[]>, r) => {
    const key = r.parcel_crop_id
    if (!acc[key]) acc[key] = []
    acc[key].push(r)
    return acc
  }, {})

  Object.values(grouped).forEach((records) => {
    records.sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
    records.forEach((r, i) => {
      if (i === 0) { r.trend = "neutral"; r.trendValue = 0; return }
      const diff = r.yield - records[i - 1].yield
      r.trend      = diff > 0 ? "up" : diff < 0 ? "down" : "neutral"
      r.trendValue = Math.abs(diff)
    })
  })

  harvestHistory.value = Object.values(grouped).flat()
}

function updatePaginatedHarvest() {
  const start = (currentPage.value - 1) * itemsPerPage
  paginatedHarvest.value = (harvestHistory.value ?? []).slice(start, start + itemsPerPage).map((r, idx) => ({
    // ✅ FIX: yield_records n'a pas d'id → on génère un id stable
    id:         r.id ?? `${r.parcel_crop_id}-${r.date}-${idx}`,
    date:       r.date,
    quantity:   r.yield,
    observation:r.notes,
    trend:      r.trend ?? "neutral",
    trendValue: r.trendValue ?? 0,
  }))
}

const totalPages = computed(() =>
  Math.max(1, Math.ceil((harvestHistory.value ?? []).length / itemsPerPage))
)

const visiblePages = computed(() => {
  const pages: (number | string)[] = []
  for (let i = 1; i <= totalPages.value; i++) pages.push(i)
  return pages
})

watch(harvestHistory, updatePaginatedHarvest, { immediate: true })
watch(currentPage,   updatePaginatedHarvest)

function prevPage()  { if (currentPage.value > 1) currentPage.value-- }
function nextPage()  { if (currentPage.value < totalPages.value) currentPage.value++ }
function goToPage(p: number | string) { if (typeof p === "number") currentPage.value = p }

async function deleteRecord(id: string) {
  try {
    await apiFetch(`/api/yield-records/${id}/`, { method: "DELETE" })
    harvestHistory.value = harvestHistory.value.filter((r) => r.id !== id)
  } catch (e) {
    console.error("Erreur suppression record:", e)
  }
}

function exportCSV() {
  const data = paginatedHarvest.value
  if (!data.length) return
  const headers = Object.keys(data[0])
  const csv = [headers.join(","), ...data.map((r) => headers.map((h) => `"${(r as any)[h]}"`).join(","))].join("\n")
  const link = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" })),
    download: "harvest_history.csv",
  })
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

// ===== SURFACE =====
// ✅ FIX: parcel.points utilise lat/lng (pas latitude/longitude)
const parcelAreaHa = computed(() => calculateParcelArea(parcelData.points))

function calculateParcelArea(points: any[]) {
  if (!points || points.length < 3) return 0
  let area = 0
  const n = points.length
  for (let i = 0; i < n; i++) {
    // ✅ FIX: lat/lng (pas latitude/longitude)
    const { lat: x1, lng: y1 } = points[i]
    const { lat: x2, lng: y2 } = points[(i + 1) % n]
    area += x1 * y2 - x2 * y1
  }
  area = Math.abs(area / 2)
  const avgLat = points.reduce((s, p) => s + p.lat, 0) / points.length
  const areaM2 = area * 111_000 * 111_000 * Math.cos((avgLat * Math.PI) / 180)
  return (areaM2 / 10_000).toFixed(2)
}

function formatM2(areaInHa: any) {
  if (!areaInHa) return "- m²"
  return `${(Number(areaInHa) * 10000).toLocaleString()} m²`
}

// ===== ANALYTICS =====
async function fetchAnalyticsData() {
  if (!authStore.isAuthenticated) return
  try {
    const data: any = await apiFetch("/api/analytics/yields/")
    analyticsData.value = Object.values(data).map((parcel: any) => ({
      ...parcel,
      mean_yield:          parcel.mean_yield ?? 0,
      mean_yield_per_area: parcel.mean_yield_per_area ?? 0,
      parcel_name:         parcel.parcel_name ?? tr('farmerParcelsShowId.unknownParcel'),
    }))
  } catch (e) {
    console.error("Erreur fetchAnalyticsData:", e)
  }
}

// ✅ FIX: parcelData.name au lieu de parcelData.parcel_name
watch(() => parcelData.name, (name) => {
  if (!name) return
  selectedParcel.value = analyticsData.value.find(
    (p) => p.parcel_name?.trim().toLowerCase() === String(name).trim().toLowerCase()
  ) ?? null
})

// ===== GESTION DES PLANTATIONS =====
function confirmDeleteCrop(id: number) {
  cropToDeleteId.value = id
  showDeleteCropModal.value = true
}

async function deleteCropConfirmed() {
  if (!cropToDeleteId.value) return
  try {
    await apiFetch(`/api/parcel-crops/${cropToDeleteId.value}/`, {
      method: "DELETE"
    })
    showDeleteCropModal.value = false
    cropToDeleteId.value = null
    await fetchParcelData()
  } catch (e) {
    console.error("Erreur lors de la suppression de la culture :", e)
  }
}

// ===== CHARGEMENT PRINCIPAL =====
async function fetchParcelData() {
  if (!authStore.isAuthenticated || !fieldIdParam) return

  try {
    const fullData: any = await apiFetch(`/api/parcels/${fieldIdParam}/full_data/`)

    Object.assign(parcelFullData, fullData)
    // ✅ FIX: parcel est directement fullData.parcel (name, points, uuid, created_at)
    Object.assign(parcelData, fullData.parcel ?? {})

    if (fullData.weather_data) updateWeatherForecast(fullData)

    // ✅ FIX: soil layers dans fullData.soil_data.data.properties.layers
    updateSoilQualities(fullData.soil_data?.data?.properties?.layers)

    // ✅ FIX: tasks depuis fullData.tasks.tasks
    updateTasks(fullData)

    await nextTick()
    updateTaskChart()
    updateYieldEvolutionChart()
    await initMap()

    // ✅ FIX: yield_records à la racine de fullData
    harvestHistory.value = fullData.yield_records ?? []
    calculateTrends()
    updatePaginatedHarvest()

    // ✅ FIX: parcel n'a pas de champ owner → on ne fait pas l'appel si undefined
    const ownerId = fullData.parcel?.owner
    if (ownerId) {
      try {
        const uData: any = await apiFetch(`/api/users/${ownerId}/`)
        Object.assign(ownerData, uData)
      } catch {
        // owner endpoint peut ne pas exister
      }
    }

  } catch (error) {
    console.error("Erreur fetchParcelData:", error)
  }
}

async function fetchParcelCrops() {
  if (!authStore.isAuthenticated || !fieldIdParam) return
  try {
    // Filtre explicite sur la parcelle courante
    const data: any = await apiFetch(`/api/parcel-crops/?parcel=${fieldIdParam}`)
    parcelCrops.value = Array.isArray(data) ? data : (data?.results ?? [])
  } catch (e) {
    console.error("Erreur fetchParcelCrops:", e)
    parcelCrops.value = []
  }
}

onMounted(() => {
  fetchParcelData()
  fetchAnalyticsData()
  fetchParcelCrops()
})
</script>

<style scoped>
.scrollbar-hidden::-webkit-scrollbar {
  display: none;
}
.scrollbar-hidden {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

#map {
  height: 100%;
  width: 100%;
}

/* Clip et coins arrondis gérés ici plutôt que par overflow-hidden sur le parent,
   pour ne pas couper les tuiles pendant l'animation CSS transform du zoom Leaflet. */
:deep(.leaflet-container) {
  border-radius: 1rem; /* rounded-2xl */
  overflow: hidden;
}

/* Accélération GPU pour fluidifier les animations de tuiles */
:deep(.leaflet-tile-pane) {
  will-change: transform;
  transform: translateZ(0);
}

/* Évite les micro-espaces entre tuiles adjacentes */
:deep(.leaflet-tile) {
  border: none !important;
}

:deep(.leaflet-bar) {
  border: none;
  box-shadow: 0 10px 15px -3px rgb(0 0 0 / 0.1);
}

:deep(.leaflet-bar a) {
  background-color: white;
  color: #112830;
  border-radius: 12px !important;
  margin-bottom: 5px;
  border: none;
}

.pop-notification-enter-active,
.pop-notification-leave-active {
  transition: all 0.4s cubic-bezier(0.175, 0.885, 0.32, 1.275);
}
.pop-notification-enter-from {
  opacity: 0;
  transform: translate(-50%, -20px) scale(0.9);
}
.pop-notification-leave-to {
  opacity: 0;
  transform: translate(-50%, -20px) scale(0.9);
}
</style>