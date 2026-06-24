// File: src/web/src/store/modules/watchlist.ts
/**
 * 自选股状态管理
 * 功能：自选股列表、持久化存储
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useWatchlistStore = defineStore('watchlist', () => {
  // 状态
  const symbols = ref<string[]>([])
  const loaded = ref(false)

  // 加载自选股
  function load() {
    if (loaded.value) return
    try {
      const saved = localStorage.getItem('watchlist')
      if (saved) {
        symbols.value = JSON.parse(saved)
      }
      loaded.value = true
    } catch (e) {
      console.error('加载自选股失败', e)
      symbols.value = []
      loaded.value = true
    }
  }

  // 保存自选股
  function save() {
    try {
      localStorage.setItem('watchlist', JSON.stringify(symbols.value))
    } catch (e) {
      console.error('保存自选股失败', e)
    }
  }

  // 添加自选
  function add(symbol: string) {
    if (!symbols.value.includes(symbol)) {
      symbols.value.push(symbol)
      save()
    }
  }

  // 移除自选
  function remove(symbol: string) {
    symbols.value = symbols.value.filter(s => s !== symbol)
    save()
  }

  // 切换自选状态
  function toggle(symbol: string) {
    if (symbols.value.includes(symbol)) {
      remove(symbol)
    } else {
      add(symbol)
    }
  }

  // 检查是否自选
  function isWatchlisted(symbol: string): boolean {
    return symbols.value.includes(symbol)
  }

  // 清空自选
  function clear() {
    symbols.value = []
    save()
  }

  return {
    symbols,
    loaded,
    load,
    add,
    remove,
    toggle,
    isWatchlisted,
    clear
  }
})