// File: src/web/src/store/modules/market.ts
/**
 * 行情状态管理
 * 功能：品种列表、实时行情、自选股管理
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export interface Quote {
  symbol: string
  last_price: number
  bid_price: number
  ask_price: number
  volume: number
  high: number
  low: number
  open: number
  close: number
  change: number
  change_pct: number
  timestamp: string
}

export const useMarketStore = defineStore('market', () => {
  // 状态
  const currentTab = ref('futures')
  const searchKeyword = ref('')
  const symbolList = ref<any[]>([])
  const quoteMap = ref<Record<string, Quote>>({})
  const loading = ref(false)
  const currentPage = ref(1)
  const pageSize = ref(20)
  const total = ref(0)
  const selectedSymbol = ref<string | null>(null)

  // 自选股
  const watchlist = ref<string[]>([])
  const isWatchlistMode = ref(false)

  // 统计数据
  const stats = computed(() => {
    const totalCount = symbolList.value.length
    let up = 0, down = 0, flat = 0
    for (const item of symbolList.value) {
      const quote = quoteMap.value[item.symbol]
      if (quote) {
        if (quote.change_pct > 0) up++
        else if (quote.change_pct < 0) down++
        else flat++
      }
    }
    return { total: totalCount, up, down, flat }
  })

  // 方法
  function setSymbolList(list: any[]) {
    symbolList.value = list
  }

  function updateQuote(symbol: string, quote: Quote) {
    quoteMap.value[symbol] = quote
  }

  function addWatchlist(symbol: string) {
    if (!watchlist.value.includes(symbol)) {
      watchlist.value.push(symbol)
      localStorage.setItem('watchlist', JSON.stringify(watchlist.value))
    }
  }

  function removeWatchlist(symbol: string) {
    watchlist.value = watchlist.value.filter(s => s !== symbol)
    localStorage.setItem('watchlist', JSON.stringify(watchlist.value))
  }

  function loadWatchlist() {
    const saved = localStorage.getItem('watchlist')
    if (saved) {
      watchlist.value = JSON.parse(saved)
    }
  }

  function toggleWatchlistMode() {
    isWatchlistMode.value = !isWatchlistMode.value
  }

  return {
    currentTab,
    searchKeyword,
    symbolList,
    quoteMap,
    loading,
    currentPage,
    pageSize,
    total,
    selectedSymbol,
    watchlist,
    isWatchlistMode,
    stats,
    setSymbolList,
    updateQuote,
    addWatchlist,
    removeWatchlist,
    loadWatchlist,
    toggleWatchlistMode
  }
})