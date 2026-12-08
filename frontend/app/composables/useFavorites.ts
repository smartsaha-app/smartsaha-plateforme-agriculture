import { useApi } from '~/composables/useApi'

export const useFavorites = () => {
  const { apiFetch } = useApi()
  const favorites = ref<any[]>([])
  const loading = ref(true)

  async function fetchFavorites() {
    loading.value = true
    try {
      const res: any = await apiFetch('/api/favorites/')
      favorites.value = Array.isArray(res) ? res : (res?.results ?? [])
    } catch (e) {
      console.error('fetchFavorites failed', e)
      favorites.value = []
    } finally {
      loading.value = false
    }
  }

  async function removeFavorite(id: number | string) {
    await apiFetch(`/api/favorites/${id}/`, { method: 'DELETE' })
    favorites.value = favorites.value.filter(f => f.id !== id)
  }

  return { favorites, loading, fetchFavorites, removeFavorite }
}